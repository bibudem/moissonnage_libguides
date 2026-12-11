"""Emplacements des fichiers du programme et des résultats.

Trois cas :
- copie du répertoire GitHub (python3 programme/serveur.py) : tout est dans le dossier du projet;
- installation avec pip : le programme est dans les paquets de Python,
  et les résultats vont dans le dossier Documents de l'utilisateur;
- version .exe (PyInstaller) : le programme est dans le fichier .exe,
  et les résultats vont dans le dossier Documents de l'utilisateur.
"""

import sys
from pathlib import Path

# Vrai dans la version .exe produite par PyInstaller.
FIGE = getattr(sys, "frozen", False)

# Dossier des modules et de l'interface.
PROGRAMME = Path(sys._MEIPASS) / "programme" if FIGE else Path(__file__).resolve().parent
INTERFACE = PROGRAMME / "interface"

# Racine des fichiers du projet : README, licence, déclaration d'IA.
RACINE = PROGRAMME.parent

# Vrai dans une copie du répertoire GitHub, reconnue à son fichier pyproject.toml.
SOURCE = not FIGE and (RACINE / "pyproject.toml").exists()


def _documents():
    """Dossier Documents de l'utilisateur. Sous Windows, il peut être déplacé
    (par exemple dans OneDrive) : Windows en donne l'emplacement réel."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        CSIDL_PERSONAL = 5  # dossier Documents
        tampon = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_PERSONAL, None, 0, tampon) == 0:
            return Path(tampon.value)
    return Path.home() / "Documents"


RESULTATS = RACINE / "resultats" if SOURCE else _documents() / "Moissonneur de LibGuides"
