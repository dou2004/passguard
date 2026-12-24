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
    python -m passguard web      # interface sur http://127.0.0.1:5000

L'interface web est locale uniquement (HTTP sur 127.0.0.1) et se verrouille après 5 minutes d'inactivité, à la requête suivante. Ne l'exposez pas sur un réseau.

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
