"""Moissonnage d'un ou de plusieurs sites LibGuides : guides, pages, sous-pages et liens."""

import argparse
import time
from pathlib import Path

import api
import guides as analyse
import robots
import stockage

DOSSIER_RESULTATS = Path(__file__).resolve().parent.parent / "resultats"


class Interruption(BaseException):
    """Arrêt demandé par l'utilisateur. Hérite de BaseException pour ne pas être
    confondue avec une erreur de guide ou de page (except Exception ne l'attrape pas)."""


class Rythme:
    """Fait attendre le délai demandé entre deux requêtes au même site."""

    def __init__(self, delai, arret=None):
        self.delai = delai
        self.arret = arret  # threading.Event, ou None
        self.derniere = 0.0

    def attendre(self):
        fin = self.derniere + self.delai
        while True:
            if self.arret is not None and self.arret.is_set():
                raise Interruption()
            reste = fin - time.monotonic()
            if reste <= 0:
                break
            time.sleep(min(reste, 0.5))
        self.derniere = time.monotonic()


def normaliser(site):
    """« boite-outils.bib.umontreal.ca/ » devient « https://boite-outils.bib.umontreal.ca »."""
    site = site.strip().rstrip("/")
    return site if site.startswith("http") else "https://" + site


def pages_a_faire(base, site):
    return base.execute(
        "SELECT pages.* FROM pages JOIN guides ON pages.guide = guides.adresse "
        "WHERE guides.site = ? AND pages.etat = 'a_faire'", (site,)).fetchall()


def moissonner_site(base, site, limite=None, signaler=print, arret=None):
    """Moissonne un site. Reprend là où un moissonnage précédent s'est arrêté."""
    site = normaliser(site)
    regles = robots.analyser(robots.telecharger(site))
    rythme = Rythme(robots.delai(regles), arret)
    signaler(f"{site} : délai de {rythme.delai} secondes entre deux requêtes.")

    # 1. Liste des guides, par l'API, à chaque lancement. Les guides déjà enregistrés
    #    sont ignorés : un moissonnage complet après un essai ajoute les guides restants.
    rythme.attendre()
    site_id = api.identifiant_du_site(api.lire(site + "/"))
    if not site_id:
        raise RuntimeError(f"Identifiant LibGuides introuvable pour {site}.")
    serveur, liste = api.liste_des_guides(site_id)
    if limite:
        liste = liste[:limite]
    types = api.types_des_guides(site_id)
    for guide in liste:
        guide["type_de_guide"] = types.get(guide["adresse"])
    stockage.ajouter_site(base, site, site_id, serveur, rythme.delai)
    deja = base.execute("SELECT count(*) FROM guides WHERE site = ?", (site,)).fetchone()[0]
    stockage.ajouter_guides(base, site, liste)
    nouveaux = base.execute("SELECT count(*) FROM guides WHERE site = ?", (site,)).fetchone()[0] - deja
    pluriel = lambda n: "s" if n > 1 else ""
    signaler(f"{site} : {len(liste)} guide{pluriel(len(liste))}, dont {nouveaux} nouveau{'x' if nouveaux > 1 else ''}.")

    # 2. Page d'accueil de chaque guide : liste des pages et liens de la première page.
    restants = base.execute("SELECT * FROM guides WHERE site = ? AND etat = 'a_faire'", (site,)).fetchall()
    for numero, guide in enumerate(restants, 1):
        adresse = guide["adresse"]
        if not robots.permis(regles, adresse):
            stockage.marquer(base, "guides", adresse, "interdit")
            continue
        try:
            rythme.attendre()
            resultat = analyse.analyser_page(api.lire(adresse), adresse)
            pages = resultat["pages"] or [{"page_id": "unique", "titre": guide["titre"],
                                           "parent_id": None, "adresse": adresse, "active": True}]
            for page in pages:
                if page["active"]:
                    page["adresse"] = adresse  # déjà téléchargée
            stockage.ajouter_pages(base, adresse, pages)
            active = next((p for p in pages if p["active"]), pages[0])
            stockage.enregistrer_liens(base, adresse, active["page_id"], resultat["liens"])
            guide_id = pages[0].get("guide_id")
            stockage.marquer(base, "guides", adresse, "fait", guide_id=guide_id)
            signaler(f"Guide {numero}/{len(restants)} : {guide['titre']} ({len(pages)} page{'s' if len(pages) > 1 else ''})")
        except Exception as erreur:
            stockage.marquer(base, "guides", adresse, "erreur")
            signaler(f"Erreur pour le guide {adresse} : {erreur}")

    # 3. Autres pages et sous-pages. Une page peut en révéler d'autres : on boucle.
    while restants := pages_a_faire(base, site):
        for numero, page in enumerate(restants, 1):
            cle = (page["guide"], page["page_id"])
            if not robots.permis(regles, page["adresse"]):
                stockage.marquer(base, "pages", cle, "interdit")
                continue
            try:
                rythme.attendre()
                resultat = analyse.analyser_page(api.lire(page["adresse"]), page["adresse"])
                stockage.ajouter_pages(base, page["guide"], resultat["pages"])
                stockage.enregistrer_liens(base, page["guide"], page["page_id"], resultat["liens"])
                signaler(f"Page {numero}/{len(restants)} : {page['titre']}")
            except Exception as erreur:
                stockage.marquer(base, "pages", cle, "erreur")
                signaler(f"Erreur pour la page {page['adresse']} : {erreur}")


def exporter(base, dossier=DOSSIER_RESULTATS):
    stockage.exporter_csv(base, dossier)
    stockage.exporter_json(base, Path(dossier) / "structure.json")
    stockage.exporter_html(base, Path(dossier) / "structure.html")
    stockage.exporter_markdown(base, Path(dossier) / "structure.md")


def main():
    parser = argparse.ArgumentParser(description="Moissonnage des guides LibGuides.")
    parser.add_argument("sites", nargs="+", help="Adresses des sites LibGuides")
    parser.add_argument("--limite", type=int, help="Nombre maximal de guides par site (pour un test)")
    args = parser.parse_args()
    base = stockage.ouvrir(DOSSIER_RESULTATS / "moissonnage.sqlite")
    for site in args.sites:
        moissonner_site(base, site, args.limite)
    exporter(base)
    print(f"Résultats dans {DOSSIER_RESULTATS}")


if __name__ == "__main__":
    main()
