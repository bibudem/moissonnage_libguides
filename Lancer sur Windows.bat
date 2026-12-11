@echo off
rem Lance le programme Moissonnage de LibGuides et ouvre son interface dans le navigateur.
chcp 65001 >nul

rem Se placer dans le dossier de ce fichier, quel que soit l'endroit d'où il est ouvert.
cd /d "%~dp0"

rem Lanceur Python de Windows (py), sinon python.
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 programme\serveur.py
  goto fin
)
where python >nul 2>nul
if %errorlevel%==0 (
  python programme\serveur.py
  goto fin
)
echo Python 3 est introuvable.
echo L'installer depuis https://www.python.org/downloads/, puis ouvrir de nouveau ce fichier.

:fin
pause
