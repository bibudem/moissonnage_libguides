"""Affichage en HTML des documents du projet (README, licence, déclaration d'IA)."""

import html
import re
import chemins

RACINE = chemins.RACINE
DOCUMENTS = {"README.md": "Documentation", "LICENSE": "Licence", "DECLARATION-IA.md": "Utilisation de l'IA"}

GABARIT = """<!DOCTYPE html>
<html lang="fr-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} · Moissonneur de LibGuides</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ max-width: 800px; margin: 0 auto; padding: 24px; font: 14px/1.5 -apple-system, BlinkMacSystemFont,
         "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }}
  h1 {{ font-size: 24px; font-weight: 600; padding-bottom: 8px; border-bottom: 1px solid #d1d9e0; }}
  h2 {{ font-size: 18px; font-weight: 600; margin-top: 24px; }}
  h3 {{ font-size: 16px; font-weight: 600; }}
  code, pre {{ font: 12px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  pre {{ padding: 16px; overflow: auto; border-radius: 6px; background: rgba(127, 127, 127, 0.1); white-space: pre-wrap; }}
  table {{ border-collapse: collapse; }} th, td {{ padding: 6px 12px; border: 1px solid #d1d9e0; text-align: left; }}
  a {{ color: #0969da; }}
</style></head><body>
<p><a href="/">Retour à l'outil</a></p>
{contenu}
</body></html>"""


def _en_ligne(texte):
    """Gras, code et hyperliens d'une ligne de Markdown."""
    texte = html.escape(texte, quote=False)
    texte = re.sub(r"`([^`]+)`", r"<code>\1</code>", texte)
    texte = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texte)
    texte = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', texte)
    return texte


def markdown_vers_html(source):
    """Conversion du Markdown simple utilisé par le projet : titres, paragraphes, listes,
    tableaux et blocs de code. Ce n'est pas un convertisseur Markdown complet."""
    sortie, liste, tableau, code, paragraphe = [], None, [], None, []

    def fermer():
        nonlocal liste, tableau, paragraphe
        if paragraphe:
            sortie.append("<p>" + " ".join(paragraphe) + "</p>")
            paragraphe = []
        if liste:
            sortie.append(f"</{liste}>")
            liste = None
        if tableau:
            lignes = [l for l in tableau if not re.fullmatch(r"\|?[\s:|-]+\|?", l)]
            cellules = [[_en_ligne(c.strip()) for c in l.strip().strip("|").split("|")] for l in lignes]
            entete = "".join(f"<th>{c}</th>" for c in cellules[0])
            corps = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in cellules[1:])
            sortie.append(f"<table><thead><tr>{entete}</tr></thead><tbody>{corps}</tbody></table>")
            tableau = []

    for ligne in source.splitlines():
        if code is not None:
            if ligne.startswith("```"):
                sortie.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
                code = None
            else:
                code.append(ligne)
            continue
        if ligne.startswith("```"):
            fermer()
            code = []
        elif titre := re.match(r"(#{1,3}) (.*)", ligne):
            fermer()
            n = len(titre.group(1))
            sortie.append(f"<h{n}>{_en_ligne(titre.group(2))}</h{n}>")
        elif element := re.match(r"\s*(?:([-*])|\d+\.) (.*)", ligne):
            type_liste = "ul" if element.group(1) else "ol"
            if liste != type_liste:
                fermer()
                sortie.append(f"<{type_liste}>")
                liste = type_liste
            sortie.append(f"<li>{_en_ligne(element.group(2))}</li>")
        elif ligne.strip().startswith("|"):
            if not tableau:
                fermer()
            tableau.append(ligne)
        elif not ligne.strip():
            fermer()
        else:
            if liste or tableau:
                fermer()
            paragraphe.append(_en_ligne(ligne.strip()))
    fermer()
    return "\n".join(sortie)


def page(nom):
    """Retourne la page HTML d'un document du projet, ou None s'il n'existe pas."""
    # Installation avec pip : les documents ne sont pas installés (voir serveur.py).
    if nom not in DOCUMENTS or not (chemins.FIGE or chemins.SOURCE):
        return None
    fichier = RACINE / nom
    if not fichier.exists():
        return None
    source = fichier.read_text(encoding="utf-8")
    if nom.endswith(".md"):
        contenu = markdown_vers_html(source)
    else:
        contenu = f"<h1>{DOCUMENTS[nom]}</h1>\n<pre>{html.escape(source)}</pre>"
    return GABARIT.format(titre=DOCUMENTS[nom], contenu=contenu)
