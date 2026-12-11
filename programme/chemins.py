"""Emplacements des fichiers du programme et des résultats.

Deux cas :
- depuis le code (python3 serveur.py) : tout est dans le dossier du projet;
- version .exe (PyInstaller) : les fichiers du programme sont dans le paquet,
  et les résultats vont dans le dossier Documents de l'utilisateur.
"""

import sys
from pathlib import Path

# Vrai dans la version .exe produite par PyInstaller.
FIGE = getattr(sys, "frozen", False)

# Racine des fichiers du programme : README, licence, interface.
RACINE = Path(sys._MEIPASS) if FIGE else Path(__file__).resolve().parent.parent
INTERFACE = RACINE / "programme" / "interface"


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


RESULTATS = _documents() / "Moissonnage de LibGuides" if FIGE else RACINE / "resultats"
