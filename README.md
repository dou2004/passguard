# PassGuard

Gestionnaire de mots de passe chiffré en ligne de commande (projet d'apprentissage : ne pas y stocker de vrais mots de passe).

## Installation
    pip install -r requirements.txt

## Utilisation
    python -m passguard init
    python -m passguard add github
    python -m passguard get github
    python -m passguard list
    python -m passguard delete github
    python -m passguard generate --length 24
    python -m passguard update github
    python -m passguard audit
    python -m passguard passwd
    python -m passguard gui      # application de bureau

## Créer le .exe (Windows)
    pip install pyinstaller
    pyinstaller --onefile --windowed --name PassGuard --paths . passguard/gui.py

L'application est dans `dist/PassGuard.exe` ; son coffre est dans `PassGuard/vault.db` du dossier utilisateur. L'historique du presse-papiers de Windows peut conserver un mot de passe copié.

## Tests
    python -m pytest

## Sécurité
- Clé dérivée du mot de passe maître avec Argon2id (le mot de passe n'est jamais stocké).
- Chaque entrée est chiffrée avec AES-256-GCM et liée à son nom.

## Modèle de menaces
Protège les identifiants et mots de passe en cas de vol du fichier `vault.db`, si le mot de passe maître est fort.

Ne protège pas :
- un ordinateur infecté (keylogger, lecture de la mémoire) ;
- les noms des entrées, stockés en clair ;
- contre la suppression ou la restauration d'une ancienne version du fichier.
