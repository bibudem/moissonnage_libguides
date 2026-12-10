"""Extraction des pages, des sous-pages et des liens d'une page de guide LibGuides."""

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

# Lien vers une page de guide : c.php?g=GUIDE&p=PAGE
MOTIF_PAGE = re.compile(r"c\.php\?g=(\d+)&(?:amp;)?p=(\d+)")

# Balises HTML sans balise de fermeture : elles n'ouvrent pas de niveau.
BALISES_VIDES = {"area", "base", "br", "col", "embed", "hr", "img", "input",
                 "link", "meta", "source", "track", "wbr"}


class _Analyseur(HTMLParser):
    """Parcourt le HTML et note les pages du menu et les liens des boîtes de contenu."""

    def __init__(self, adresse):
        super().__init__(convert_charrefs=True)
        self.adresse = adresse
        self.pile = []          # balises ouvertes : (nom, classes)
        self.pages = []         # dict(guide_id, page_id, titre, parent_id)
        self.liens = []         # dict(adresse, texte)
        self.titre = ""
        self._lien_en_cours = None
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
            page = MOTIF_PAGE.search(href)
            if page and self._niveau_menu() and not self._dans("pager"):
                self._lien_en_cours = {"type": "page", "guide_id": page.group(1),
                                       "page_id": page.group(2), "texte": "",
                                       "niveau": self._niveau_menu(),
                                       "adresse": urljoin(self.adresse, href),
                                       "active": self._dans_element_actif()}
            elif self._dans("s-lib-box-content") and not self._dans("s-lib-profile-container"):
                # Les liens du profil du bibliothécaire ne sont pas des ressources citées.
                self._lien_en_cours = {"type": "lien", "adresse": urljoin(self.adresse, href),
                                       "texte": ""}
        if nom == "title":
            self._lien_en_cours = {"type": "titre", "texte": ""}
        if nom not in BALISES_VIDES:
            self.pile.append((nom, classes))

    def handle_data(self, texte):
        if self._lien_en_cours is not None:
            self._lien_en_cours["texte"] += texte

    def handle_endtag(self, nom):
        if nom in ("a", "title") and self._lien_en_cours is not None:
            self._terminer(self._lien_en_cours)
            self._lien_en_cours = None
        # Fermer jusqu'à la balise correspondante (tolère le HTML mal formé).
        for i in range(len(self.pile) - 1, -1, -1):
            if self.pile[i][0] == nom:
                del self.pile[i:]
                break

    def _terminer(self, element):
        texte = " ".join(element["texte"].split())
        if element["type"] == "titre":
            self.titre = texte
        elif element["type"] == "lien":
            self.liens.append({"adresse": element["adresse"], "texte": texte})
        else:
            niveau = element["niveau"]
            parent = self._dernier_par_niveau.get(niveau - 1)
            self._dernier_par_niveau[niveau] = element["page_id"]
            if all(p["page_id"] != element["page_id"] for p in self.pages):
                self.pages.append({"guide_id": element["guide_id"], "page_id": element["page_id"],
                                   "titre": texte, "parent_id": parent,
                                   "adresse": element["adresse"], "active": element["active"]})


def analyser_page(html, adresse):
    """Retourne le titre, les pages du menu et les liens des boîtes de contenu d'une page."""
    analyseur = _Analyseur(adresse)
    analyseur.feed(html)
    return {"titre": analyseur.titre, "pages": analyseur.pages, "liens": analyseur.liens}
