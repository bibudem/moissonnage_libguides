"""Lecture et application du fichier robots.txt d'un site LibGuides."""

from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

# Nom que le programme donne au serveur à chaque requête.
AGENT = "moissonnage_libguides/0.1"

# Délai minimal entre deux requêtes, en secondes, même si le site en demande moins.
DELAI_MINIMAL = 10


def telecharger(site):
    """Télécharge le texte du fichier robots.txt du site."""
    url = site.rstrip("/") + "/robots.txt"
    requete = Request(url, headers={"User-Agent": AGENT})
    with urlopen(requete, timeout=30) as reponse:
        return reponse.read().decode("utf-8", errors="replace")


def analyser(texte):
    """Transforme le texte du robots.txt en règles interrogeables."""
    regles = RobotFileParser()
    regles.parse(texte.splitlines())
    return regles


def delai(regles):
    """Délai à respecter entre deux requêtes : celui du site, ou le délai minimal."""
    demande = regles.crawl_delay(AGENT) or 0
    return max(demande, DELAI_MINIMAL)


def permis(regles, url):
    """Indique si le robots.txt autorise le programme à consulter cette adresse."""
    return regles.can_fetch(AGENT, url)


def plans_du_site(regles):
    """Adresses des plans du site déclarés dans le robots.txt (liste vide s'il n'y en a pas)."""
    return regles.site_maps() or []
