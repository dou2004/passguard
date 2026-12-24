import argparse
import getpass
import sys

from .generator import generate
from .vault import Vault, VaultError


def main() -> None:
    parser = argparse.ArgumentParser(prog="passguard")
    parser.add_argument("--vault", default="vault.db", help="fichier du coffre")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("list")
    for command in ("audit", "passwd", "web"):
        sub.add_parser(command)
    for command in ("add", "get", "update", "delete"):
        sub.add_parser(command).add_argument("name")
    sub.add_parser("generate").add_argument("--length", type=int, default=20)
    args = parser.parse_args()

    try:
        if args.command == "generate":
            print(generate(args.length))
            return
        if args.command == "web":
            from .web import create_app
            print("Ouvrez http://127.0.0.1:5000 (Ctrl+C pour arrêter)")
            create_app(args.vault).run(host="127.0.0.1", port=5000, threaded=False)
            return
        master = getpass.getpass("Mot de passe maître : ")
        if args.command == "init" and master != getpass.getpass("Confirmer : "):
            raise VaultError("Les mots de passe ne correspondent pas.")
        vault = Vault(args.vault, master, create=args.command == "init")
        if args.command == "init":
            print("Coffre créé.")
        elif args.command == "add":
            username = input("Identifiant : ")
            password = getpass.getpass("Mot de passe (vide = générer) : ") or generate()
            vault.add(args.name, username, password)
            print("Entrée ajoutée.")
        elif args.command == "get":
            entry = vault.get(args.name)
            print(f"Identifiant : {entry['username']}\nMot de passe : {entry['password']}")
        elif args.command == "update":
            old = vault.get(args.name)
            username = input("Identifiant (vide = inchangé) : ") or old["username"]
            password = getpass.getpass("Mot de passe (vide = inchangé) : ") or old["password"]
            vault.update(args.name, username, password)
            print("Entrée modifiée.")
        elif args.command == "audit":
            for name, issues in vault.audit().items():
                print(f"{name} : {', '.join(issues)}")
            print(f"{len(vault.audit())} entrée(s) à corriger.")
        elif args.command == "passwd":
            new = getpass.getpass("Nouveau mot de passe maître : ")
            if new != getpass.getpass("Confirmer : "):
                raise VaultError("Les mots de passe ne correspondent pas.")
            vault.change_master(new)
            print("Mot de passe maître modifié.")
        elif args.command == "list":
            print("\n".join(vault.list()) or "Coffre vide.")
        elif args.command == "delete":
            vault.delete(args.name)
            print("Entrée supprimée.")
        vault.close()
    except (VaultError, ValueError) as error:
        sys.exit(f"Erreur : {error}")


if __name__ == "__main__":
    main()
