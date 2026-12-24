import pytest

from passguard.generator import generate
from passguard.vault import Vault, VaultError

MASTER = "phrase-secrete-de-test"


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "v.db")
    Vault(p, MASTER, create=True).close()
    return p


def test_add_get_delete(path):
    vault = Vault(path, MASTER)
    vault.add("github", "demo", "s3cret")
    assert vault.get("github") == {"username": "demo", "password": "s3cret"}
    vault.delete("github")
    assert vault.list() == []


def test_wrong_master(path):
    with pytest.raises(VaultError):
        Vault(path, "mauvais-mot-de-passe")


def test_no_plaintext_on_disk(path):
    vault = Vault(path, MASTER)
    vault.add("site", "demo", "TRES-SECRET-123")
    vault.close()
    with open(path, "rb") as f:
        assert b"TRES-SECRET-123" not in f.read()


def test_generate():
    assert len(generate(24)) == 24


def test_update_audit_change_master(path):
    vault = Vault(path, MASTER)
    vault.add("a", "u", "abc")
    vault.add("b", "u", "abc")
    assert vault.audit()["a"] == ["faible", "réutilisé"]
    vault.update("b", "u", "Long-Mot-De-Passe-42")
    assert vault.audit() == {"a": ["faible"]}
    vault.change_master("nouvelle-phrase-de-test")
    vault.close()
    with pytest.raises(VaultError):
        Vault(path, MASTER)
    assert Vault(path, "nouvelle-phrase-de-test").get("a")["password"] == "abc"
