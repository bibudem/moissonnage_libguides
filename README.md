# Moissonneur de LibGuides

Moissonneur de LibGuides recueille la structure et les hyperliens des guides LibGuides d'un ou de plusieurs établissements.

## Introduction

LibGuides est la plateforme de Springshare qui sert à publier des guides de bibliothèque. Un guide comporte une ou plusieurs pages. Une page peut comporter des sous-pages. Les pages contiennent des hyperliens vers des ressources : bases de données, revues, livres et sites Web.

Le moissonnage du Web est l'extraction automatique de données d'un ou de plusieurs sites Web, en vue de leur utilisation dans un autre contexte.

Pour chaque site LibGuides, le programme produit :

- la liste des guides, avec leur type et leur licence;
- les pages et les sous-pages de chaque guide;
- les hyperliens de chaque page.

Le programme fonctionne sur l'ordinateur de l'utilisateur. Son interface s'affiche dans le navigateur Web.

## Installation

### Windows

Les étapes suivantes décrivent le téléchargement avec Microsoft Edge. Edge affiche des avertissements pour un fichier téléchargé peu répandu.

1. Sur la page « Releases » du répertoire GitHub, cliquer sur **moissonneur_libguides.exe**.
2. Si Edge affiche « Que voulez-vous faire avec moissonneur_libguides.exe? », cliquer sur **Enregistrer**.
3. Edge affiche « moissonneur_libguides.exe n'est pas fréquemment téléchargé ». Placer le pointeur sur ce message, cliquer sur l'icône **…**, puis sur **Conserver**.
4. Dans la fenêtre « Vérifiez que vous faites confiance à moissonneur_libguides.exe avant de l'ouvrir », cliquer sur la flèche à droite de **Supprimer**, puis sur **Conserver quand même**.
5. Cliquer sur **Ouvrir un fichier**.

### macOS, ou Windows avec Python

Cette installation exige Python 3.8 ou une version plus récente, à installer à partir de la page [Python, « Downloads »](https://www.python.org/downloads/). Python fournit pip, son outil d'installation.

Dans le Terminal (macOS) ou dans PowerShell (Windows), taper la commande d'installation :

```
python3 -m pip install https://github.com/bibudem/moissonneur_libguides/archive/refs/tags/v0.1.5.zip
```

Sous Windows, remplacer `python3` par `py`. Pour une nouvelle version, taper la même commande avec le nouveau numéro.

Pour lancer le programme, taper `python3 -m moissonneur_libguides`.

## Fonctionnement

Au lancement, une invite de commandes s'ouvre, puis l'interface s'affiche dans le navigateur. L'invite de commandes doit rester ouverte pendant le moissonnage. Fermer l'invite de commandes ferme le programme.

1. Inscrire les adresses des sites dans le champ **Sites LibGuides**, une adresse par ligne.
2. Pour un essai, cocher **Limiter le nombre de guides par site**, puis inscrire un nombre. Les guides sont alors sélectionnés par ordre alphabétique de titre. Ils ne forment pas un échantillon représentatif.
3. Cliquer sur **Lancer**.
4. Suivre l'avancement dans la section « Progression ».
5. À la fin, télécharger les fichiers de la section « Fichiers ».

Le bouton **Arrêter** interrompt le moissonnage. Le bouton **Lancer** le reprend là où il s'est arrêté, et ajoute les guides publiés depuis le moissonnage précédent. Le bouton **Supprimer les résultats** supprime les fichiers et la structure : le moissonnage suivant recommence au début.

## Résultats

| Fichier | Contenu |
|---|---|
| `guides.csv` | Un guide par ligne : adresse, site, titre, identifiant, état, type et licence. |
| `pages.csv` | Une page par ligne : guide, identifiant, titre, page parente, adresse et état. |
| `hyperliens.csv` | Un hyperlien par ligne : guide, page, adresse et texte de l'hyperlien. |
| `structure.json` | Hiérarchie des sites, des guides, des pages et des hyperliens. |
| `structure.html` | Hiérarchie, sous forme de page Web dépliable. |
| `structure.md` | Hiérarchie, sous forme de liste à puces en Markdown. |

Dans `pages.csv`, la colonne `parent_id` contient l'identifiant de la page parente d'une sous-page. La colonne `etat` a l'une des valeurs suivantes :

- `fait` : élément moissonné;
- `a_faire` : élément en attente;
- `erreur` : élément non moissonné à cause d'une erreur;
- `interdit` : élément exclu par le fichier robots.txt du site.

Le nom de chaque fichier téléchargé commence par la date du moissonnage, par exemple `2026-12-10_guides.csv`. Les fichiers sont aussi conservés dans le dossier `Documents/Moissonneur de LibGuides`.

Les fichiers CSV s'ouvrent dans Excel. Le fichier `structure.json` s'importe dans OpenRefine, ou dans Excel par Power Query.

## Types de guide

L'auteur d'un guide lui attribue un type dans LibGuides. L'usage des types varie d'un établissement à l'autre.

| Numéro | Type |
|---|---|
| 1 | Guide général |
| 2 | Guide de cours |
| 3 | Guide disciplinaire |
| 4 | Guide thématique |
| 5 | Guide interne |

Un guide sans type apparaît comme « Guide ».

## Règles de moissonnage

Chaque site déclare dans un fichier robots.txt les pages qu'un robot d'indexation peut consulter et le délai à respecter entre deux requêtes. Le programme lit ce fichier avant de moissonner un site. Il exclut les pages interdites et attend au moins 10 secondes entre deux requêtes. Chaque page demande une requête : un site de 1 000 pages demande environ 2 h 50.

Le programme relève la licence Creative Commons déclarée dans la page d'accueil de chaque guide. Une licence déclarée peut viser une partie des guides seulement : à l'Université de Montréal, elle vise les guides créés par les Bibliothèques. Un guide sans licence déclarée est protégé par le droit d'auteur. Avant un moissonnage, consulter les conditions d'utilisation de chaque site.

Le programme recueille des titres, la structure des guides et l'adresse des hyperliens. Il ne copie pas le texte des guides. Pour une question sur l'utilisation équitable, consulter le service du droit d'auteur de votre établissement.

## Architecture fonctionnelle

| Fichier | Rôle |
|---|---|
| `programme/robots.py` | Lecture et application du fichier robots.txt. |
| `programme/api.py` | Identifiant du site, liste des guides et type de chaque guide, par l'API publique de LibGuides. |
| `programme/guides.py` | Extraction des pages, des sous-pages, des hyperliens et de la licence d'une page de guide. |
| `programme/stockage.py` | Base SQLite, exportations CSV, JSON, HTML et Markdown. |
| `programme/moissonnage.py` | Enchaînement des étapes pour un site. |
| `programme/serveur.py` | Serveur Web local, qui sert l'interface et pilote le moissonnage. |
| `programme/documents.py` | Affichage du README, de la licence et de la déclaration dans l'interface. |
| `programme/chemins.py` | Emplacement des fichiers du programme et des résultats. |
| `programme/__main__.py` | Démarrage du programme installé par pip. |
| `programme/interface` | Page de l'interface et logos. |
| `pyproject.toml` | Description du paquet installé par pip. |
| `.github/workflows/windows.yml` | Construction du `.exe`. |
| `outils` | Signature et publication des versions. |
| `cles-publiques` | Clés publiques de vérification des signatures. |

### Étapes du moissonnage d'un site

1. Le programme lit le fichier robots.txt du site.
2. Il lit la page d'accueil du site pour trouver son identifiant LibGuides (`site_id`).
3. Il obtient la liste des guides par le service de gadgets logiciels de LibGuides (`widgets.php`), sans clé d'authentification. Il interroge le serveur américain (`lgapi-us.libapps.com`), puis le serveur canadien (`lgapi-ca.libapps.com`).
4. Il obtient le type de chaque guide par une requête au service pour chaque type.
5. Il lit la page d'accueil de chaque guide. Le menu du guide donne la liste des pages (hyperliens `c.php?g=…&p=…`). Une page dont l'hyperlien est imbriqué sous une autre page est une sous-page. Le premier hyperlien vers `creativecommons.org/licenses/` ou `creativecommons.org/publicdomain/` donne la licence.
6. Il lit chacune des autres pages.
7. Il exporte les résultats.

Les hyperliens retenus sont ceux des boîtes de contenu des pages (classe `s-lib-box-content`). Les hyperliens de l'en-tête, du pied de page, du menu et des boîtes de profil du bibliothécaire sont exclus.

Le programme enregistre chaque guide, chaque page et chaque hyperlien dans la base `moissonnage.sqlite`, dès son extraction. L'état de chaque élément permet de reprendre un moissonnage interrompu.

### Copie du répertoire GitHub

Dans une copie du répertoire GitHub, les résultats sont dans le dossier `resultats`.

- Interface : `python3 programme/serveur.py`.
- Ligne de commande : `python3 programme/moissonnage.py boite-outils.bib.umontreal.ca --limite 3`.

### Publication d'une version

GitHub Actions construit le `.exe` avec PyInstaller, à chaque étiquette de version. La construction teste le démarrage du programme et produit une attestation de provenance. La version est créée en brouillon.

1. Mettre à jour le numéro de version dans `pyproject.toml` et dans la commande d'installation du README.
2. Créer l'étiquette et l'envoyer : `git tag vX.Y.Z`, puis `git push origin vX.Y.Z`.
3. Attendre la fin de la construction, dans l'onglet **Actions** du répertoire GitHub.
4. Sur le Mac de l'auteur, lancer `outils/signer_version.sh vX.Y.Z`. Le script signe le `.exe`, vérifie la signature, la joint au brouillon, puis publie la version après confirmation.

Une version publiée est immuable. Une version publiée autrement que par ce script n'a pas de signature, et ne peut plus en recevoir.

### Signature

Chaque version contient la signature du `.exe` (`moissonneur_libguides.exe.sig`). La signature prouve que le fichier vient de l'auteur. Chaque Mac qui signe a sa propre clé, dans le dossier `cles-publiques`.

Pour vérifier un fichier téléchargé, placer le `.exe` et sa signature dans le même dossier, puis lancer :

```
openssl dgst -sha256 -verify cles-publiques/macbook.pem -signature moissonneur_libguides.exe.sig moissonneur_libguides.exe
```

Le message « Verified OK » confirme la signature. Pour une version signée sur l'autre Mac, remplacer `macbook.pem` par `mac-mini.pem`. La commande `openssl` est présente sous macOS et dans Git pour Windows.

L'attestation de provenance se vérifie avec GitHub CLI :

```
gh attestation verify moissonneur_libguides.exe --repo bibudem/moissonneur_libguides
```

Pour ajouter un Mac, produire sa clé publique dans le dossier du projet :

```
swift outils/signer.swift cle-publique > cles-publiques/NOM-DU-MAC.pem
```

## Licence

Le code est publié sous licence MIT. Les logos des Bibliothèques de l'Université de Montréal sont exclus de cette licence.

## Sources

- [Taylor & Francis, « Measuring Actual Practices: A Computational Analysis of LibGuides in Academic Libraries »](https://doi.org/10.1080/19322909.2021.1964014), Hennesy et Adams, Journal of Web Librarianship, 2021.
- [IASSIST Quarterly, « Taking count: A computational analysis of data resources on academic LibGuides »](https://doi.org/10.29173/iq1040), Hennesy, Kubas et McBurney, 2023.
- [Office québécois de la langue française, « moissonnage du Web »](https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/26507119/moissonnage-du-web), Grand dictionnaire terminologique.
