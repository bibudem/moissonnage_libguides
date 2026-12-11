"""Extraction des pages, des sous-pages et des hyperliens d'une page de guide LibGuides."""

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

# Hyperlien vers une page de guide : c.php?g=GUIDE&p=PAGE
MOTIF_PAGE = re.compile(r"c\.php\?g=(\d+)&(?:amp;)?p=(\d+)")

# Hyperlien vers une licence Creative Commons, par exemple
# creativecommons.org/licenses/by-nc-sa/4.0/ ou creativecommons.org/publicdomain/zero/1.0/
MOTIF_LICENCE = re.compile(r"creativecommons\.org/(licenses|publicdomain)/([a-z-]+)/(\d\.\d)?", re.I)

# Balises HTML sans balise de fermeture : elles n'ouvrent pas de niveau.
BALISES_VIDES = {"area", "base", "br", "col", "embed", "hr", "img", "input",
                 "link", "meta", "source", "track", "wbr"}


class _Analyseur(HTMLParser):
    """Parcourt le HTML et note les pages du menu et les hyperliens des boîtes de contenu."""

    def __init__(self, adresse):
        super().__init__(convert_charrefs=True)
        self.adresse = adresse
        self.pile = []          # balises ouvertes : (nom, classes)
        self.pages = []         # dict(guide_id, page_id, titre, parent_id)
        self.hyperliens = []         # dict(adresse, texte)
        self.titre = ""
        self.licence = None     # première licence Creative Commons trouvée dans la page
        self._hyperlien_en_cours = None
        self._dernier_par_niveau = {}  # niveau d'imbrication -> page_id

    def _dans(self, classe):
        return any(classe in classes for _, classes in self.pile)

    def _dans_element_actif(self):
        """Indique si l'élément de liste (li) le plus proche porte la classe « active »."""
        for nom, classes in reversed(self.pile):
            if nom == "li":
                return "active" in classes
        return False

    def _niveau_menu(self):
        """Nombre de listes de menu (ul.nav) ouvertes, hors liste « Next/Previous » (ul.pager)."""
        return sum(1 for nom, classes in self.pile if nom == "ul" and "nav" in classes)

    def handle_starttag(self, nom, attributs):
        attributs = dict(attributs)
        classes = (attributs.get("class") or "").split()
        if nom == "a" and attributs.get("href"):
            href = attributs["href"]
            if self.licence is None:
                self.licence = nom_de_licence(href)
            page = MOTIF_PAGE.search(href)
            if page and self._niveau_menu() and not self._dans("pager"):
                self._hyperlien_en_cours = {"type": "page", "guide_id": page.group(1),
                                       "page_id": page.group(2), "texte": "",
                                       "niveau": self._niveau_menu(),
                                       "adresse": urljoin(self.adresse, href),
                                       "active": self._dans_element_actif()}
            elif self._dans("s-lib-box-content") and not self._dans("s-lib-profile-container"):
                # Les hyperliens du profil du bibliothécaire ne sont pas des ressources citées.
                self._hyperlien_en_cours = {"type": "hyperlien", "adresse": urljoin(self.adresse, href),
                                       "texte": ""}
        if nom == "title":
            self._hyperlien_en_cours = {"type": "titre", "texte": ""}
        if nom not in BALISES_VIDES:
            self.pile.append((nom, classes))

    def handle_data(self, texte):
        if self._hyperlien_en_cours is not None:
            self._hyperlien_en_cours["texte"] += texte

    def handle_endtag(self, nom):
        if nom in ("a", "title") and self._hyperlien_en_cours is not None:
            self._terminer(self._hyperlien_en_cours)
            self._hyperlien_en_cours = None
        # Fermer jusqu'à la balise correspondante (tolère le HTML mal formé).
        for i in range(len(self.pile) - 1, -1, -1):
            if self.pile[i][0] == nom:
                del self.pile[i:]
                break

    def _terminer(self, element):
        texte = " ".join(element["texte"].split())
        if element["type"] == "titre":
            self.titre = texte
        elif element["type"] == "hyperlien":
            self.hyperliens.append({"adresse": element["adresse"], "texte": texte})
        else:
            niveau = element["niveau"]
            parent = self._dernier_par_niveau.get(niveau - 1)
            self._dernier_par_niveau[niveau] = element["page_id"]
            if all(p["page_id"] != element["page_id"] for p in self.pages):
                self.pages.append({"guide_id": element["guide_id"], "page_id": element["page_id"],
                                   "titre": texte, "parent_id": parent,
                                   "adresse": element["adresse"], "active": element["active"]})


def nom_de_licence(adresse):
    """Nom d'une licence Creative Commons d'après son adresse, par exemple « CC BY-NC 4.0 ».
    Retourne None si l'adresse ne mène pas à une licence Creative Commons."""
    licence = MOTIF_LICENCE.search(adresse)
    if not licence:
        return None
    famille, code, version = licence.groups()
    if famille.lower() == "publicdomain":
        return f"CC0 {version}" if code.lower() == "zero" and version else "Domaine public"
    return " ".join(filter(None, ["CC", code.upper(), version]))


def analyser_page(html, adresse):
    """Retourne le titre, les pages du menu, les hyperliens des boîtes de contenu
    et la licence Creative Commons déclarée dans la page (None si aucune)."""
    analyseur = _Analyseur(adresse)
    analyseur.feed(html)
    return {"titre": analyseur.titre, "pages": analyseur.pages, "hyperliens": analyseur.hyperliens,
            "licence": analyseur.licence}
