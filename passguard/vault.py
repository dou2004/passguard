"""Coffre-fort chiffré : Argon2id + AES-256-GCM, stockage SQLite."""
import json
import os
import sqlite3

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

CHECK = b"passguard-check"


class VaultError(Exception):
    pass


def derive_key(master: str, salt: bytes) -> bytes:
    return hash_secret_raw(master.encode(), salt, time_cost=3, memory_cost=65536,
                           parallelism=4, hash_len=32, type=Type.ID)


class Vault:
    def __init__(self, path: str, master: str, create: bool = False):
        exists = os.path.exists(path)
        if create and exists:
            raise VaultError("Le coffre existe déjà.")
        if not create and not exists:
            raise VaultError("Coffre introuvable. Lancez d'abord : init")
        if create and len(master) < 12:
            raise VaultError("Mot de passe maître trop court (12 caractères minimum).")
        self.db = sqlite3.connect(path, check_same_thread=False)
        if create:
            salt = os.urandom(16)
            self.aes = AESGCM(derive_key(master, salt))
            with self.db:
                self.db.execute("CREATE TABLE meta (salt BLOB, verifier BLOB)")
                self.db.execute("CREATE TABLE entries (name TEXT PRIMARY KEY, data BLOB)")
                self.db.execute("INSERT INTO meta VALUES (?, ?)",
                                (salt, self._encrypt(CHECK, b"meta")))
        else:
            salt, verifier = self.db.execute("SELECT salt, verifier FROM meta").fetchone()
            self.aes = AESGCM(derive_key(master, salt))
            try:
                self._decrypt(verifier, b"meta")
            except InvalidTag:
                self.db.close()
                raise VaultError("Mot de passe maître incorrect.") from None

    def _encrypt(self, data: bytes, context: bytes) -> bytes:
        nonce = os.urandom(12)
        return nonce + self.aes.encrypt(nonce, data, context)

    def _decrypt(self, blob: bytes, context: bytes) -> bytes:
        return self.aes.decrypt(blob[:12], blob[12:], context)

    def add(self, name: str, username: str, password: str) -> None:
        data = json.dumps({"username": username, "password": password}).encode()
        try:
            with self.db:
                self.db.execute("INSERT INTO entries VALUES (?, ?)",
                                (name, self._encrypt(data, name.encode())))
        except sqlite3.IntegrityError:
            raise VaultError("Une entrée porte déjà ce nom.") from None

    def get(self, name: str) -> dict:
        row = self.db.execute("SELECT data FROM entries WHERE name = ?", (name,)).fetchone()
        if row is None:
            raise VaultError("Entrée introuvable.")
        try:
            return json.loads(self._decrypt(row[0], name.encode()))
        except InvalidTag:
            raise VaultError("Entrée altérée.") from None

    def update(self, name: str, username: str, password: str) -> None:
        data = json.dumps({"username": username, "password": password}).encode()
        with self.db:
            cursor = self.db.execute("UPDATE entries SET data = ? WHERE name = ?",
                                     (self._encrypt(data, name.encode()), name))
            if not cursor.rowcount:
                raise VaultError("Entrée introuvable.")

    def change_master(self, new_master: str) -> None:
        if len(new_master) < 12:
            raise VaultError("Mot de passe maître trop court (12 caractères minimum).")
        entries = {name: self.get(name) for name in self.list()}
        old_aes, salt = self.aes, os.urandom(16)
        self.aes = AESGCM(derive_key(new_master, salt))
        try:
            with self.db:  # tout ou rien
                self.db.execute("UPDATE meta SET salt = ?, verifier = ?",
                                (salt, self._encrypt(CHECK, b"meta")))
                for name, entry in entries.items():
                    self.db.execute("UPDATE entries SET data = ? WHERE name = ?",
                                    (self._encrypt(json.dumps(entry).encode(), name.encode()), name))
        except Exception:
            self.aes = old_aes
            raise

    def audit(self) -> dict[str, list[str]]:
        problems, seen = {}, {}
        for name in self.list():
            password = self.get(name)["password"]
            seen.setdefault(password, []).append(name)
            kinds = sum(any(test(c) for c in password) for test in
                        (str.islower, str.isupper, str.isdigit, lambda c: not c.isalnum()))
            if len(password) < 12 or kinds < 3:
                problems.setdefault(name, []).append("faible")
        for names in seen.values():
            if len(names) > 1:
                for name in names:
                    problems.setdefault(name, []).append("réutilisé")
        return problems

    def list(self) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT name FROM entries ORDER BY name")]

    def delete(self, name: str) -> None:
        with self.db:
            if not self.db.execute("DELETE FROM entries WHERE name = ?", (name,)).rowcount:
                raise VaultError("Entrée introuvable.")

    def close(self) -> None:
        self.db.close()
