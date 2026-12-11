#!/bin/bash
# Signe le .exe d'une version en brouillon avec la clé de ce Mac (clé de Portulan),
# joint la signature au brouillon, puis publie la version après confirmation.
# Usage, dans le dossier du projet : outils/signer_version.sh v0.1.0
# Exige GitHub CLI (gh, connecté par gh auth login), swift (xcode-select --install) et openssl.
set -euo pipefail
cd "$(dirname "$0")/.."

version="${1:?Usage : outils/signer_version.sh VERSION, par exemple v0.1.0}"
depot="bibudem/moissonneur_libguides"
fichier="moissonneur_libguides.exe"

command -v gh >/dev/null || { echo "GitHub CLI (gh) est introuvable. L'installer, puis se connecter : gh auth login"; exit 1; }
command -v swift >/dev/null || { echo "swift est introuvable. Installer les outils de développement : xcode-select --install"; exit 1; }
ls cles-publiques/*.pem >/dev/null 2>&1 || { echo "Aucune clé publique dans cles-publiques/. La produire : swift outils/signer.swift cle-publique > cles-publiques/NOM-DU-MAC.pem"; exit 1; }

# La version doit exister et être encore en brouillon : une version publiée est immuable
# et ne peut plus recevoir de signature.
brouillon="$(gh release view "$version" --repo "$depot" --json isDraft --jq .isDraft 2>/dev/null || true)"
if [ -z "$brouillon" ]; then
  echo "Aucune version $version sur GitHub. Attendre la fin de la construction (onglet Actions), puis relancer ce script."
  exit 1
fi
if [ "$brouillon" != "true" ]; then
  echo "La version $version est déjà publiée. Une version publiée ne peut plus recevoir de signature."
  echo "Créer une nouvelle version (étiquette suivante), puis relancer ce script."
  exit 1
fi

travail="$(mktemp -d)"

echo "1/4  Téléchargement de $fichier ($version, brouillon)"
gh release download "$version" --repo "$depot" --pattern "$fichier" --dir "$travail"

echo "2/4  Signature avec la clé de ce Mac"
swift outils/signer.swift signer "$travail/$fichier" "$travail/$fichier.sig"

echo "3/4  Vérification avec les clés publiques du répertoire"
cle_valide=""
for cle in cles-publiques/*.pem; do
  if openssl dgst -sha256 -verify "$cle" -signature "$travail/$fichier.sig" "$travail/$fichier" >/dev/null 2>&1; then
    cle_valide="$cle"
  fi
done
if [ -z "$cle_valide" ]; then
  echo "     La signature ne correspond à aucune clé de cles-publiques/. La version reste en brouillon."
  exit 1
fi
echo "     Signature valide, clé $cle_valide"
gh release upload "$version" "$travail/$fichier.sig" --repo "$depot"

read -r -p "4/4  Publier la version $version? Elle deviendra immuable. (O/N) " reponse
if [[ "$reponse" =~ ^[Oo]$ ]]; then
  gh release edit "$version" --repo "$depot" --draft=false
  echo "     Version $version publiée."
else
  echo "     Version $version laissée en brouillon."
fi
