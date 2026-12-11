# Moissonnage de LibGuides

Moissonnage de LibGuides recueille la structure et les liens des guides LibGuides d'un ou de plusieurs établissements.

## Introduction

LibGuides est la plateforme de Springshare qui sert à publier des guides de bibliothèque. Un guide comporte une ou plusieurs pages. Une page peut comporter des sous-pages. Les pages contiennent des liens vers des ressources : bases de données, revues, livres et sites Web.

Le moissonnage du Web est l'extraction automatique de données d'un ou de plusieurs sites Web, en vue de leur utilisation dans un autre contexte.

Pour chaque site LibGuides, le programme produit :

- la liste des guides et leur type;
- les pages et les sous-pages de chaque guide;
- les liens de chaque page.

Le programme fonctionne sur l'ordinateur de l'utilisateur. Son interface s'affiche dans le navigateur Web.

## Installation

Deux versions existent :

- version `.exe`, pour Windows : un seul fichier, sans autre installation;
- version Python, pour macOS, ou pour Windows quand Python est installé.

### Version .exe

Les étapes suivantes décrivent le téléchargement avec Microsoft Edge. Edge et Windows affichent des avertissements pour un fichier téléchargé peu répandu.

1. Sur la page « Releases » du répertoire GitHub, cliquer sur **moissonnage_libguides.exe**.
2. Si Edge affiche « Que voulez-vous faire avec moissonnage_libguides.exe? », cliquer sur **Enregistrer**.
3. Edge affiche « moissonnage_libguides.exe n'est pas fréquemment téléchargé ». Placer le pointeur sur ce message, cliquer sur l'icône **…**, puis sur **Conserver**.
4. Dans la fenêtre « Vérifiez que vous faites confiance à moissonnage_libguides.exe avant de l'ouvrir », cliquer sur la flèche à droite de **Supprimer**, puis sur **Conserver quand même**.
5. Cliquer sur **Ouvrir un fichier**. L'interface s'ouvre dans le navigateur.

### Version Python

Cette version exige Python 3.8 ou une version plus récente. Pip, l'outil d'installation de Python, est fourni avec Python.

1. Installer Python à partir de la page [Python, « Downloads »](https://www.python.org/downloads/).
2. Ouvrir le Terminal (macOS) ou PowerShell (Windows).
3. Taper la commande d'installation.

Sous macOS :

```
python3 -m pip install https://github.com/bibudem/moissonnage_libguides/archive/refs/tags/v0.1.3.zip
```

Sous Windows :

```
py -m pip install https://github.com/bibudem/moissonnage_libguides/archive/refs/tags/v0.1.3.zip
```

Pour lancer le programme, taper `python3 -m moissonnage_libguides` (macOS) ou `py -m moissonnage_libguides` (Windows). L'interface s'ouvre dans le navigateur.

Pour installer une nouvelle version, taper la même commande d'installation, avec le numéro de la nouvelle version.

## Fonctionnement

Au lancement, une fenêtre de commandes s'ouvre : le Terminal sous macOS, une fenêtre noire sous Windows. L'interface s'ouvre ensuite dans le navigateur. La fenêtre de commandes doit rester ouverte pendant le moissonnage.

1. Inscrire les adresses des sites dans le champ **Sites LibGuides**, une adresse par ligne.
2. Pour un essai, cocher **Limiter le nombre de guides par site**, puis inscrire un nombre.
3. Cliquer sur **Lancer**.
4. Suivre l'avancement dans la section « Progression ».
5. À la fin, télécharger les fichiers de la section « Fichiers ».

Le bouton **Arrêter** interrompt le moissonnage. Le bouton **Lancer** le reprend là où il s'est arrêté. Un nouveau lancement ajoute aussi les guides publiés depuis le moissonnage précédent.

Le bouton **Effacer les résultats** supprime les résultats. Le moissonnage suivant recommence alors au début.

Avec la limite, les guides sont sélectionnés par ordre alphabétique de titre. Ils ne forment pas un échantillon représentatif.

Pour fermer le programme, fermer la fenêtre de commandes.

### Délai

Le programme attend au moins 10 secondes entre deux requêtes à un même site. Chaque page demande une requête. Un site de 1 000 pages demande donc environ 2 h 50.

## Résultats

Le programme produit six fichiers :

| Fichier | Contenu |
|---|---|
| `guides.csv` | Un guide par ligne : adresse, site, titre, identifiant, état et type de guide. |
| `pages.csv` | Une page par ligne : guide, identifiant, titre, page parente, adresse et état. |
| `liens.csv` | Un lien par ligne : guide, page, adresse et texte du lien. |
| `structure.json` | La hiérarchie complète : sites, guides, pages et liens. |
| `structure.html` | La hiérarchie complète, sous forme de page Web dépliable. |
| `structure.md` | La hiérarchie complète, sous forme de liste à puces en Markdown. |

Les fichiers CSV s'ouvrent dans Excel. Dans `pages.csv`, la colonne `parent_id` est vide pour une page et contient l'identifiant de la page parente pour une sous-page.

La colonne `etat` a l'une des valeurs suivantes :

- `fait` : élément moissonné;
- `a_faire` : élément en attente;
- `erreur` : élément non moissonné à cause d'une erreur;
- `interdit` : élément exclu par le fichier robots.txt du site.

Au téléchargement, le nom de chaque fichier commence par la date du moissonnage, par exemple `2026-12-10_guides.csv`.

Les fichiers sont aussi conservés sur l'ordinateur :

- version Python et version `.exe` : dossier `Documents/Moissonnage de LibGuides`;
- copie du répertoire GitHub : dossier `resultats` du projet.

Le fichier `structure.json` s'ouvre dans Firefox, qui affiche une arborescence dépliable. Il s'importe aussi dans OpenRefine ou dans Excel, par Power Query.

## Types de guide

L'auteur d'un guide lui attribue un type dans LibGuides. L'usage des types varie d'un établissement à l'autre. Le programme nomme les types d'après leur numéro dans LibGuides :

| Numéro | Type |
|---|---|
| 1 | Guide général |
| 2 | Guide de cours |
| 3 | Guide disciplinaire |
| 4 | Guide thématique |
| 5 | Guide interne |

Un guide sans type apparaît comme « Guide ».

## Règles de moissonnage

Chaque site déclare dans un fichier robots.txt les pages qu'un programme peut consulter et le délai à respecter entre deux requêtes. Le programme lit ce fichier avant de moissonner un site. Il exclut les pages interdites et applique le délai demandé, d'au moins 10 secondes.

Les conditions d'utilisation et les licences varient d'un site à l'autre. Par exemple, les guides des Bibliothèques de l'Université de Montréal sont publiés sous licence CC BY 4.0. Avant un moissonnage, consulter les conditions d'utilisation de chaque site.

Le programme recueille des titres, la structure des guides et l'adresse des liens. Il ne copie pas le texte des guides. Pour une question sur l'utilisation équitable, consulter le service du droit d'auteur de votre établissement.

## Architecture fonctionnelle

Le dossier `programme` contient les modules suivants :

| Module | Rôle |
|---|---|
| `robots.py` | Lecture et application du fichier robots.txt. |
| `api.py` | Identifiant du site, liste des guides et type de chaque guide, par l'API publique de LibGuides. |
| `guides.py` | Extraction des pages, des sous-pages et des liens d'une page de guide. |
| `stockage.py` | Base SQLite, exports CSV, JSON, HTML et Markdown. |
| `moissonnage.py` | Enchaînement des étapes pour un site. |
| `serveur.py` | Serveur Web local, qui sert l'interface et pilote le moissonnage. |
| `documents.py` | Affichage du README, de la licence et de la déclaration dans l'interface. |
| `chemins.py` | Emplacement des fichiers du programme et des résultats. |
| `__main__.py` | Démarrage de la version Python installée avec pip. |
| `interface` | Page de l'interface et logos. |

### Étapes du moissonnage d'un site

1. Le programme lit le fichier robots.txt du site.
2. Il lit la page d'accueil du site pour trouver son identifiant LibGuides (`site_id`).
3. Il obtient la liste des guides par le service de widgets de LibGuides (`widgets.php`), sans clé d'authentification. Il interroge le serveur américain (`lgapi-us.libapps.com`), puis le serveur canadien (`lgapi-ca.libapps.com`).
4. Il obtient le type de chaque guide par une requête à l'API pour chaque type.
5. Il lit la page d'accueil de chaque guide. Le menu du guide donne la liste des pages (liens `c.php?g=…&p=…`). Une page dont le lien est imbriqué sous une autre page est une sous-page.
6. Il lit chacune des autres pages.
7. Il exporte les résultats.

Les liens retenus sont ceux des boîtes de contenu des pages (classe `s-lib-box-content`). Les liens de l'en-tête, du pied de page, du menu et des boîtes de profil du bibliothécaire sont exclus.

### Reprise

Le programme enregistre chaque guide, chaque page et chaque lien dans la base `moissonnage.sqlite`, dès son extraction. L'état de chaque guide et de chaque page permet de reprendre un moissonnage interrompu.

### Version Python

Le fichier `pyproject.toml` décrit le paquet installé par pip. Le dossier `programme` est installé sous le nom `moissonnage_libguides`. Le README, la licence et la déclaration ne sont pas installés : l'interface les affiche sur GitHub.

Une copie du répertoire GitHub fonctionne aussi sans installation, avec `Lancer sur Mac.command` ou `Lancer sur Windows.bat`.

### Ligne de commande

Dans une copie du répertoire GitHub, le moissonnage fonctionne aussi sans l'interface :

```
python3 programme/moissonnage.py boite-outils.bib.umontreal.ca --limite 3
```

L'option `--limite` fixe le nombre de guides par site.

### Version Windows

GitHub Actions construit `moissonnage_libguides.exe` avec PyInstaller, à chaque étiquette de version (`v1.0.0`, par exemple). La construction teste le démarrage du programme, produit une attestation de provenance, puis joint le fichier à la page « Releases ». Le fichier `.github/workflows/windows.yml` décrit ces étapes.

Les versions publiées sont immuables : leurs fichiers et leur étiquette ne changent plus après la publication.

### Signature

Chaque version publiée contient la signature du fichier `.exe` (`moissonnage_libguides.exe.sig`). La signature prouve que le fichier vient de l'auteur. Les clés publiques qui la vérifient sont dans le dossier `cles-publiques`.

Pour vérifier un fichier téléchargé, placer le `.exe` et sa signature dans le même dossier, puis lancer :

```
openssl dgst -sha256 -verify cles-publiques/NOM-DU-MAC.pem -signature moissonnage_libguides.exe.sig moissonnage_libguides.exe
```

Le message « Verified OK » confirme la signature. La commande `openssl` est présente sous macOS et dans Git pour Windows.

L'attestation de provenance se vérifie avec GitHub CLI :

```
gh attestation verify moissonnage_libguides.exe --repo bibudem/moissonnage_libguides
```

### Publication d'une version

1. Créer une étiquette de version et l'envoyer : `git tag v0.1.0`, puis `git push origin v0.1.0`.
2. Attendre la fin de la construction, dans l'onglet **Actions** du répertoire GitHub. La version apparaît en brouillon dans la page « Releases ».
3. Sur le Mac de l'auteur, lancer `outils/signer_version.sh v0.1.0`. Le script signe le `.exe`, vérifie la signature, la joint au brouillon, puis publie la version après confirmation.

La version doit être publiée par ce script seulement. Une version publiée autrement n'a pas de signature, et elle ne peut plus en recevoir.

## Licence

Le code est publié sous licence MIT. Les logos des Bibliothèques de l'Université de Montréal sont exclus de cette licence.

## Sources

- [Taylor & Francis, « Measuring Actual Practices: A Computational Analysis of LibGuides in Academic Libraries »](https://doi.org/10.1080/19322909.2021.1964014), Hennesy et Adams, Journal of Web Librarianship, 2021.
- [IASSIST Quarterly, « Taking count: A computational analysis of data resources on academic LibGuides »](https://doi.org/10.29173/iq1040), Hennesy, Kubas et McBurney, 2023.
- [Office québécois de la langue française, « moissonnage du Web »](https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/26507119/moissonnage-du-web), Grand dictionnaire terminologique.
