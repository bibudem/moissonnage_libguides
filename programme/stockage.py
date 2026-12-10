"""Enregistrement des résultats dans une base SQLite, et export en CSV et en JSON."""

import csv
import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites (
    adresse TEXT PRIMARY KEY, site_id TEXT, serveur TEXT, delai REAL);
CREATE TABLE IF NOT EXISTS guides (
    adresse TEXT PRIMARY KEY, site TEXT, titre TEXT, guide_id TEXT,
    etat TEXT DEFAULT 'a_faire');
CREATE TABLE IF NOT EXISTS pages (
    guide TEXT, page_id TEXT, titre TEXT, parent_id TEXT, adresse TEXT,
    etat TEXT DEFAULT 'a_faire', PRIMARY KEY (guide, page_id));
CREATE TABLE IF NOT EXISTS liens (
    numero INTEGER PRIMARY KEY AUTOINCREMENT, guide TEXT, page_id TEXT,
    adresse TEXT, texte TEXT);
"""


def ouvrir(chemin):
    """Ouvre (ou crée) la base et ses tables."""
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(chemin)
    base.row_factory = sqlite3.Row
    base.executescript(SCHEMA)
    return base


def ajouter_site(base, adresse, site_id, serveur, delai):
    base.execute("INSERT OR REPLACE INTO sites VALUES (?, ?, ?, ?)",
                 (adresse, site_id, serveur, delai))
    base.commit()


def ajouter_guides(base, site, guides):
    """Ajoute les guides d'un site; ceux déjà présents sont ignorés."""
    base.executemany("INSERT OR IGNORE INTO guides (adresse, site, titre) VALUES (?, ?, ?)",
                     [(g["adresse"], site, g["titre"]) for g in guides])
    base.commit()


def ajouter_pages(base, guide, pages):
    """Ajoute les pages d'un guide; celles déjà présentes sont ignorées."""
    base.executemany(
        "INSERT OR IGNORE INTO pages (guide, page_id, titre, parent_id, adresse) VALUES (?, ?, ?, ?, ?)",
        [(guide, p["page_id"], p["titre"], p["parent_id"], p["adresse"]) for p in pages])
    base.commit()


def enregistrer_liens(base, guide, page_id, liens):
    """Remplace les liens d'une page et la marque comme faite, en une seule opération."""
    with base:
        base.execute("DELETE FROM liens WHERE guide = ? AND page_id = ?", (guide, page_id))
        base.executemany("INSERT INTO liens (guide, page_id, adresse, texte) VALUES (?, ?, ?, ?)",
                         [(guide, page_id, l["adresse"], l["texte"]) for l in liens])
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
    """Écrit guides.csv, pages.csv et liens.csv (UTF-8 avec BOM, pour Excel)."""
    Path(dossier).mkdir(parents=True, exist_ok=True)
    for table in ("guides", "pages", "liens"):
        curseur = base.execute(f"SELECT * FROM {table}")
        with open(Path(dossier) / f"{table}.csv", "w", newline="", encoding="utf-8-sig") as f:
            ecrivain = csv.writer(f)
            ecrivain.writerow([c[0] for c in curseur.description])
            ecrivain.writerows(curseur.fetchall())


def exporter_json(base, chemin):
    """Écrit la hiérarchie site > guides > pages > liens dans un seul fichier JSON."""
    resultat = []
    for site in base.execute("SELECT * FROM sites"):
        site = dict(site)
        site["guides"] = []
        for guide in base.execute("SELECT * FROM guides WHERE site = ?", (site["adresse"],)):
            guide = dict(guide)
            guide["pages"] = []
            for page in base.execute("SELECT * FROM pages WHERE guide = ?", (guide["adresse"],)):
                page = dict(page)
                page["liens"] = [dict(l) for l in base.execute(
                    "SELECT adresse, texte FROM liens WHERE guide = ? AND page_id = ?",
                    (guide["adresse"], page["page_id"]))]
                guide["pages"].append(page)
            site["guides"].append(guide)
        resultat.append(site)
    Path(chemin).write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
