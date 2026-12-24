# PassGuard

[![tests](https://github.com/dou2004/passguard/actions/workflows/ci.yml/badge.svg)](https://github.com/dou2004/passguard/actions)

Gestionnaire de mots de passe chiffré pour Windows, avec application de bureau et ligne de commande.

> Projet d'apprentissage : n'y stockez pas de vrais mots de passe.

## Fonctionnalités
- Coffre protégé par un mot de passe maître (12 caractères minimum)
- Ajout, affichage, modification, suppression et recherche d'entrées
- Génération de mots de passe forts
- Audit des mots de passe faibles ou réutilisés
- Copie avec effacement du presse-papiers après 30 secondes
- Verrouillage après 5 minutes d'inactivité

## Téléchargement
Récupérez `PassGuard.exe` dans la page [Releases](https://github.com/dou2004/passguard/releases), puis double-cliquez dessus. Le fichier n'étant pas signé, Windows SmartScreen peut afficher un avertissement.

## Lancer depuis le code source
Nécessite Python 3.12 ou 3.13 standard (la version « free-threaded » 3.13t n'est pas compatible).

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m passguard gui
```

## Ligne de commande
| Commande | Action |
|---|---|
| `python -m passguard init` | Créer le coffre |
| `python -m passguard add github` | Ajouter une entrée |
| `python -m passguard get github` | Afficher une entrée |
| `python -m passguard update github` | Modifier une entrée |
| `python -m passguard delete github` | Supprimer une entrée |
| `python -m passguard list` | Lister les entrées |
| `python -m passguard audit` | Vérifier les mots de passe |
| `python -m passguard passwd` | Changer le mot de passe maître |
| `python -m passguard generate --length 24` | Générer un mot de passe |

## Emplacement du coffre
- `PassGuard.exe` : `PassGuard\vault.db` dans le dossier utilisateur
- `python -m passguard gui` : `vault.db` à la racine du projet
- Ligne de commande : `vault.db` dans le dossier courant (option `--vault` pour en choisir un autre)

## Sécurité
- Clé dérivée du mot de passe maître avec Argon2id ; ce mot de passe n'est jamais enregistré.
- Identifiants et mots de passe chiffrés avec AES-256-GCM, chaque entrée étant liée à son nom.

## Modèle de menaces
PassGuard protège les identifiants et mots de passe en cas de vol du fichier `vault.db`, si le mot de passe maître est fort.

Il ne protège pas :
- un ordinateur infecté (enregistreur de frappe, lecture de la mémoire) ;
- les noms des entrées, stockés en clair ;
- contre la suppression ou la restauration d'une ancienne version du fichier ;
- les mots de passe conservés par l'historique du presse-papiers de Windows.

## Développement
```powershell
python -m pytest
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name PassGuard --paths . passguard\gui.py
```
