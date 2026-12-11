#!/bin/bash
# Lance le programme Moissonnage de LibGuides et ouvre son interface dans le navigateur.

# Se placer dans le dossier de ce fichier, quel que soit l'endroit d'où il est ouvert.
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 est introuvable."
  echo "L'installer depuis https://www.python.org/downloads/, puis ouvrir de nouveau ce fichier."
  read -n 1 -s -r -p "Appuyer sur une touche pour fermer cette fenêtre."
  exit 1
fi

python3 programme/serveur.py
