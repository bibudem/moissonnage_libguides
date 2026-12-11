"""Enregistrement des résultats dans une base SQLite, et exportation en CSV, en JSON, en HTML et en Markdown."""

import csv
import html
import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites (
    adresse TEXT PRIMARY KEY, site_id TEXT, serveur TEXT, delai REAL);
CREATE TABLE IF NOT EXISTS guides (
    adresse TEXT PRIMARY KEY, site TEXT, titre TEXT, guide_id TEXT,
    etat TEXT DEFAULT 'a_faire', type_de_guide TEXT, licence TEXT);
CREATE TABLE IF NOT EXISTS pages (
    guide TEXT, page_id TEXT, titre TEXT, parent_id TEXT, adresse TEXT,
    etat TEXT DEFAULT 'a_faire', PRIMARY KEY (guide, page_id));
CREATE TABLE IF NOT EXISTS hyperliens (
    numero INTEGER PRIMARY KEY AUTOINCREMENT, guide TEXT, page_id TEXT,
    adresse TEXT, texte TEXT);
"""


def ouvrir(chemin):
    """Ouvre (ou crée) la base et ses tables."""
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(chemin)
    base.row_factory = sqlite3.Row
    # Base créée par une version précédente : la table liens devient hyperliens.
    tables = [t[0] for t in base.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    if "liens" in tables and "hyperliens" not in tables:
        base.execute("ALTER TABLE liens RENAME TO hyperliens")
    base.executescript(SCHEMA)
    # Base créée par une version précédente : ajouter les colonnes manquantes.
    colonnes = [c[1] for c in base.execute("PRAGMA table_info(guides)")]
    for colonne in ("type_de_guide", "licence"):
        if colonne not in colonnes:
            base.execute(f"ALTER TABLE guides ADD COLUMN {colonne} TEXT")
    return base


def ajouter_site(base, adresse, site_id, serveur, delai):
    base.execute("INSERT OR REPLACE INTO sites VALUES (?, ?, ?, ?)",
                 (adresse, site_id, serveur, delai))
    base.commit()


def ajouter_guides(base, site, guides):
    """Ajoute les guides d'un site; ceux déjà présents sont ignorés."""
    base.executemany("INSERT OR IGNORE INTO guides (adresse, site, titre, type_de_guide) VALUES (?, ?, ?, ?)",
                     [(g["adresse"], site, g["titre"], g.get("type_de_guide")) for g in guides])
    base.commit()


def ajouter_pages(base, guide, pages):
    """Ajoute les pages d'un guide; celles déjà présentes sont ignorées."""
    base.executemany(
        "INSERT OR IGNORE INTO pages (guide, page_id, titre, parent_id, adresse) VALUES (?, ?, ?, ?, ?)",
        [(guide, p["page_id"], p["titre"], p["parent_id"], p["adresse"]) for p in pages])
    base.commit()


def enregistrer_hyperliens(base, guide, page_id, hyperliens):
    """Remplace les hyperliens d'une page et la marque comme faite, en une seule opération."""
    with base:
        base.execute("DELETE FROM hyperliens WHERE guide = ? AND page_id = ?", (guide, page_id))
        base.executemany("INSERT INTO hyperliens (guide, page_id, adresse, texte) VALUES (?, ?, ?, ?)",
                         [(guide, page_id, l["adresse"], l["texte"]) for l in hyperliens])
        base.execute("UPDATE pages SET etat = 'fait' WHERE guide = ? AND page_id = ?",
                     (guide, page_id))


def marquer(base, table, cle, etat, **valeurs):
    """Change l'état d'un guide (cle = adresse) ou d'une page (cle = (guide, page_id))."""
    colonnes = ", ".join([f"{nom} = ?" for nom in ["etat", *valeurs]])
    if table == "guides":
        base.execute(f"UPDATE guides SET {colonnes} WHERE adresse = ?", (etat, *valeurs.values(), cle))
    else:
        base.execute(f"UPDATE pages SET {colonnes} WHERE guide = ? AND page_id = ?",
                     (etat, *valeurs.values(), *cle))
    base.commit()


def a_faire(base, table):
    """Éléments qui restent à traiter (pour la reprise après interruption)."""
    return base.execute(f"SELECT * FROM {table} WHERE etat = 'a_faire'").fetchall()


def exporter_csv(base, dossier):
    """Écrit guides.csv, pages.csv et hyperliens.csv (UTF-8 avec BOM, pour Excel)."""
    Path(dossier).mkdir(parents=True, exist_ok=True)
    for table in ("guides", "pages", "hyperliens"):
        curseur = base.execute(f"SELECT * FROM {table}")
        with open(Path(dossier) / f"{table}.csv", "w", newline="", encoding="utf-8-sig") as f:
            ecrivain = csv.writer(f)
            ecrivain.writerow([c[0] for c in curseur.description])
            ecrivain.writerows(curseur.fetchall())


def hierarchie(base):
    """Reconstruit la hiérarchie site > guides > pages > hyperliens. Source commune des exportations."""
    resultat = []
    for site in base.execute("SELECT * FROM sites"):
        site = dict(site)
        site["guides"] = []
        for guide in base.execute("SELECT * FROM guides WHERE site = ?", (site["adresse"],)):
            guide = dict(guide)
            guide["pages"] = []
            for page in base.execute("SELECT * FROM pages WHERE guide = ?", (guide["adresse"],)):
                page = dict(page)
                page["hyperliens"] = [dict(l) for l in base.execute(
                    "SELECT adresse, texte FROM hyperliens WHERE guide = ? AND page_id = ?",
                    (guide["adresse"], page["page_id"]))]
                guide["pages"].append(page)
            site["guides"].append(guide)
        resultat.append(site)
    return resultat


def exporter_json(base, chemin):
    """Écrit la hiérarchie dans un seul fichier JSON."""
    Path(chemin).write_text(json.dumps(hierarchie(base), ensure_ascii=False, indent=2), encoding="utf-8")


def _nombre(n, mot):
    """« 1 page », « 6 pages »."""
    return f"{n} {mot}{'s' if n > 1 else ''}"


def _contenu(*parties):
    """« 2 sous-pages, 14 hyperliens » (les parties nulles sont omises)."""
    return ", ".join(_nombre(n, mot) for n, mot in parties if n)


def _arbre(sites):
    """Parcourt la hiérarchie et produit des nœuds (niveau, titre, adresse, type, licence, contenu)."""
    for site in sites:
        yield 0, site["adresse"], site["adresse"], "Site", "", _nombre(len(site["guides"]), "guide")
        for guide in site["guides"]:
            yield (1, guide["titre"], guide["adresse"], guide.get("type_de_guide") or "Guide",
                   guide.get("licence") or "", _nombre(len(guide["pages"]), "page"))
            yield from _pages(guide["pages"], None, 2)


def _pages(pages, parent, niveau):
    for page in [p for p in pages if p["parent_id"] == parent]:
        sous_pages = [p for p in pages if p["parent_id"] == page["page_id"]]
        yield (niveau, page["titre"], page["adresse"], "Sous-page" if parent else "Page", "",
               _contenu((len(sous_pages), "sous-page"), (len(page["hyperliens"]), "hyperlien")))
        yield from _pages(pages, page["page_id"], niveau + 1)
        for hyperlien in page["hyperliens"]:
            yield niveau + 1, hyperlien["texte"] or hyperlien["adresse"], hyperlien["adresse"], "Hyperlien", "", ""


def exporter_markdown(base, chemin):
    """Écrit la structure sous forme de liste à puces indentée (structure.md)."""
    lignes = ["# Structure des guides LibGuides", ""]
    for niveau, titre, adresse, type_, licence, contenu in _arbre(hierarchie(base)):
        titre = titre.replace("[", "\\[").replace("]", "\\]")
        details = ", ".join(filter(None, [type_, licence, contenu]))
        # Adresse entre chevrons : les parenthèses qu'elle contient ne coupent pas l'hyperlien (norme CommonMark).
        lignes.append(f"{'  ' * niveau}- [{titre}](<{adresse}>) ({details})")
    Path(chemin).write_text("\n".join(lignes) + "\n", encoding="utf-8")


GABARIT_HTML = """<!DOCTYPE html>
<html lang="fr-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Structure des guides LibGuides</title>
<style>
  :root {{ color-scheme: light dark; --fond: #ffffff; --bordure: #d1d9e0; --texte: #1f2328; --discret: #59636e; --hyperlien: #0969da; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --fond: #0d1117; --bordure: #3d444d; --texte: #f0f6fc; --discret: #9198a1; --hyperlien: #4493f8; }} }}
  body {{ max-width: 1280px; margin: 0 auto; padding: 24px; background: var(--fond); color: var(--texte);
         font: 14px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }}
  h1 {{ font-size: 20px; font-weight: 600; margin: 0 0 16px; padding-bottom: 8px; border-bottom: 1px solid var(--bordure); }}
  a {{ color: var(--texte); text-decoration: none; }} a:hover {{ color: var(--hyperlien); text-decoration: underline; }}
  .ligne, .colonnes {{ display: flex; align-items: center; gap: 4px; min-height: 28px; padding: 0 4px; }}
  .colonnes {{ color: var(--discret); font-size: 12px; font-weight: 600; border-bottom: 1px solid var(--bordure); margin-bottom: 8px; }}
  .colonnes span:first-child {{ padding-left: 20px; }}
  .titre {{ flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .type {{ flex: none; width: 136px; color: var(--discret); font-size: 12px; }}
  .licence {{ flex: none; width: 112px; color: var(--discret); font-size: 12px; }}
  .contenu {{ flex: none; width: 160px; text-align: right; color: var(--discret); font-size: 12px; }}
  summary {{ list-style: none; cursor: pointer; }} summary::-webkit-details-marker {{ display: none; }}
  summary .ligne::before, .feuille::before {{ content: ""; flex: none; width: 16px; height: 16px; }}
  summary .ligne::before {{ background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%237d8590' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 4l4 4-4 4'/%3E%3C/svg%3E") no-repeat center; transition: transform 0.1s; }}
  details[open] > summary .ligne::before {{ transform: rotate(90deg); }}
  .enfants {{ margin-left: 11px; padding-left: 8px; border-left: 1px solid var(--bordure); }}
</style></head><body>
<h1>Structure des guides LibGuides</h1>
<div class="colonnes"><span class="titre">Titre</span><span class="type">Type</span><span class="licence">Licence</span><span class="contenu">Contenu</span></div>
{arbre}
</body></html>"""


def exporter_html(base, chemin):
    """Écrit la structure dans une page HTML autonome, dépliable sans JavaScript (structure.html)."""
    noeuds = list(_arbre(hierarchie(base)))
    sortie, pile = [], []
    for i, (niveau, titre, adresse, type_, licence, contenu) in enumerate(noeuds):
        while pile and pile[-1] >= niveau:  # fermer les niveaux terminés
            pile.pop()
            sortie.append("</div></details>")
        ligne = (f'<a class="titre" href="{html.escape(adresse)}" title="{html.escape(titre)}">{html.escape(titre)}</a>'
                 f'<span class="type">{type_}</span><span class="licence">{licence}</span><span class="contenu">{contenu}</span>')
        a_des_enfants = i + 1 < len(noeuds) and noeuds[i + 1][0] > niveau
        if a_des_enfants:
            ouvert = " open" if niveau == 0 else ""
            sortie.append(f'<details{ouvert}><summary><div class="ligne">{ligne}</div></summary><div class="enfants">')
            pile.append(niveau)
        else:
            sortie.append(f'<div class="ligne feuille">{ligne}</div>')
    sortie.extend("</div></details>" for _ in pile)
    Path(chemin).write_text(GABARIT_HTML.format(arbre="\n".join(sortie)), encoding="utf-8")
