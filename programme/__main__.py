"""Démarrage du programme installé avec pip : python -m moissonnage_libguides."""

import sys
from pathlib import Path


def main():
    # Les modules du programme s'importent entre eux par leur seul nom (import api).
    # Leur dossier doit donc être dans le chemin de recherche de Python.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import serveur
    serveur.main()


if __name__ == "__main__":
    main()
