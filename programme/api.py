"""Liste des guides d'un site LibGuides, par le service public de gadgets logiciels de LibGuides (sans clé)."""

import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from robots import AGENT

# Serveurs régionaux de l'API de Springshare, essayés dans l'ordre.
# Seuls lgapi-us et lgapi-ca ont été vérifiés.
SERVEURS = ["lgapi-us.libapps.com", "lgapi-ca.libapps.com"]

# Types de guide de LibGuides, par numéro. Le 3 (Subject Guide) est documenté par
# Hennesy et Adams (2021); les autres sont déduits des titres des guides de chaque type.
TYPES_DE_GUIDE = {1: "Guide général", 2: "Guide de cours", 3: "Guide disciplinaire",
                  4: "Guide thématique", 5: "Guide interne"}

# Une entrée de la liste renvoyée par l'API : <li><a href=\"ADRESSE\" ...>TITRE<i ...
MOTIF_GUIDE = re.compile(r'<li><a href=\\"(.*?)\\"[^>]*>(.*?)<i ')


def lire(url):
    """Télécharge une page et retourne son texte."""
    requete = Request(url, headers={"User-Agent": AGENT})
    with urlopen(requete, timeout=60) as reponse:
        return reponse.read().decode("utf-8", errors="replace")


def identifiant_du_site(html_accueil):
    """Trouve l'identifiant LibGuides du site (site_id) dans le code de sa page d'accueil."""
    resultat = re.search(r'site_id["\'\s:=]+(\d+)', html_accueil)
    return resultat.group(1) if resultat else None


def analyser_liste(texte):
    """Extrait l'adresse et le titre de chaque guide de la réponse de l'API, sans doublon."""
    guides = []
    deja_vus = set()
    for adresse, titre in MOTIF_GUIDE.findall(texte):
        # Le texte est échappé comme une chaîne JSON : json.loads le rétablit.
        adresse = json.loads(f'"{adresse}"')
        titre = json.loads(f'"{titre}"')
        if adresse not in deja_vus:
            deja_vus.add(adresse)
            guides.append({"adresse": adresse, "titre": titre})
    return guides


def liste_des_guides(site_id, type_de_guide=None):
    """Retourne le serveur qui a répondu et la liste des guides du site.

    type_de_guide : None pour tous les guides, ou un numéro (3 = guides par discipline).
    """
    parametres = f"site_id={site_id}&widget_type=1&output_format=1&num_results=0"
    if type_de_guide is not None:
        parametres += f"&guide_types={type_de_guide}"
    for serveur in SERVEURS:
        try:
            texte = lire(f"https://{serveur}/widgets.php?{parametres}")
        except (HTTPError, URLError):
            # Le serveur ne connaît pas ce site (erreur 404) : essayer le suivant.
            continue
        return serveur, analyser_liste(texte)
    raise RuntimeError(f"Aucun serveur de l'API ne connaît le site {site_id}.")


def types_des_guides(site_id):
    """Retourne le type de chaque guide, par adresse : une requête à l'API par type."""
    types = {}
    for numero, nom in TYPES_DE_GUIDE.items():
        _, guides = liste_des_guides(site_id, numero)
        for guide in guides:
            types[guide["adresse"]] = nom
    return types
