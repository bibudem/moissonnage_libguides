"""Serveur Web local : affiche l'interface et pilote le moissonnage."""

import json
import threading
import webbrowser
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import chemins
import documents
import moissonnage
import stockage

DOSSIER_INTERFACE = chemins.INTERFACE
BASE = moissonnage.DOSSIER_RESULTATS / "moissonnage.sqlite"
# Tableaux, puis la structure dans trois formats.
FICHIERS_RESULTATS = ["guides.csv", "pages.csv", "hyperliens.csv", "structure.json", "structure.html", "structure.md"]
TYPES_MIME = {".html": "text/html; charset=utf-8", ".svg": "image/svg+xml",
              ".csv": "text/csv; charset=utf-8", ".json": "application/json; charset=utf-8",
              ".md": "text/markdown; charset=utf-8"}

# État partagé entre le fil de moissonnage et les requêtes de l'interface.
etat = {"en_cours": False, "termine": False, "messages": deque(maxlen=200)}
arret = threading.Event()


def signaler(message):
    etat["messages"].append(f"{datetime.now():%H:%M:%S}  {message}")


def compteurs():
    """Nombre de guides, de pages et d'hyperliens dans la base, et estimation du temps restant."""
    if not BASE.exists():
        return {}
    base = stockage.ouvrir(BASE)
    lire = lambda sql: base.execute(sql).fetchone()[0]
    resultat = {
        "guides": lire("SELECT count(*) FROM guides"),
        "guides_faits": lire("SELECT count(*) FROM guides WHERE etat != 'a_faire'"),
        "pages": lire("SELECT count(*) FROM pages"),
        "pages_faites": lire("SELECT count(*) FROM pages WHERE etat != 'a_faire'"),
        "hyperliens": lire("SELECT count(*) FROM hyperliens"),
        "erreurs": lire("SELECT (SELECT count(*) FROM guides WHERE etat = 'erreur')"
                        " + (SELECT count(*) FROM pages WHERE etat = 'erreur')"),
    }
    # Une ligne par site : mêmes compteurs, et licences déclarées dans les guides moissonnés.
    resultat["sites"] = [dict(ligne) for ligne in base.execute("""
        SELECT sites.adresse,
               (SELECT count(*) FROM guides WHERE site = sites.adresse) AS guides,
               (SELECT count(*) FROM guides WHERE site = sites.adresse AND etat != 'a_faire') AS guides_faits,
               (SELECT count(*) FROM pages JOIN guides ON pages.guide = guides.adresse
                WHERE guides.site = sites.adresse) AS pages,
               (SELECT count(*) FROM pages JOIN guides ON pages.guide = guides.adresse
                WHERE guides.site = sites.adresse AND pages.etat != 'a_faire') AS pages_faites,
               (SELECT count(*) FROM hyperliens JOIN guides ON hyperliens.guide = guides.adresse
                WHERE guides.site = sites.adresse) AS hyperliens
        FROM sites""")]
    # Nombre de guides moissonnés par licence; licence vide : aucune licence déclarée.
    for site in resultat["sites"]:
        site["licences"] = [dict(ligne) for ligne in base.execute(
            "SELECT licence, count(*) AS guides FROM guides WHERE site = ? AND etat = 'fait' "
            "GROUP BY licence ORDER BY licence IS NULL, licence", (site["adresse"],))]
    delai = lire("SELECT coalesce(max(delai), 10) FROM sites")
    reste = (resultat["guides"] - resultat["guides_faits"]) + (resultat["pages"] - resultat["pages_faites"])
    resultat["minutes_restantes"] = round(reste * delai / 60)
    base.close()
    return resultat


def moissonner(sites, limite):
    """Exécuté dans un fil séparé : moissonne chaque site, puis exporte les résultats."""
    base = stockage.ouvrir(BASE)
    try:
        for site in sites:
            try:
                moissonnage.moissonner_site(base, site, limite, signaler, arret)
            except moissonnage.Interruption:
                raise
            except Exception as erreur:
                signaler(f"Site abandonné, {site} : {erreur}")
        signaler("Moissonnage terminé.")
        etat["termine"] = True
    except moissonnage.Interruption:
        signaler("Moissonnage arrêté. Relancer le moissonnage pour reprendre où il s'est arrêté.")
    finally:
        moissonnage.exporter(base)
        signaler("Résultats exportés.")
        base.close()
        etat["en_cours"] = False


class Gestionnaire(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # pas de journal de chaque requête dans le Terminal

    def _envoyer(self, code, contenu, type_mime, nom_fichier=None):
        self.send_response(code)
        self.send_header("Content-Type", type_mime)
        self.send_header("Cache-Control", "no-store")  # toujours la version actuelle des fichiers
        if nom_fichier:
            self.send_header("Content-Disposition", f'attachment; filename="{nom_fichier}"')
        self.end_headers()
        self.wfile.write(contenu)

    def _json(self, donnees, code=200):
        self._envoyer(code, json.dumps(donnees, ensure_ascii=False).encode(), TYPES_MIME[".json"])

    def do_GET(self):
        chemin = self.path.split("?")[0]
        if chemin == "/":
            chemin = "/index.html"
        if chemin == "/etat":
            fichiers = [n for n in FICHIERS_RESULTATS if (moissonnage.DOSSIER_RESULTATS / n).exists()]
            return self._json({"en_cours": etat["en_cours"], "termine": etat["termine"],
                               "messages": list(etat["messages"]), "compteurs": compteurs(),
                               "fichiers": fichiers})
        if chemin.startswith("/documents/"):
            contenu = documents.page(chemin[11:])
            if contenu:
                return self._envoyer(200, contenu.encode(), TYPES_MIME[".html"])
            if chemin[11:] in documents.DOCUMENTS:
                # Installation avec pip : le document est affiché sur GitHub.
                self.send_response(302)
                self.send_header("Location", "https://github.com/bibudem/moissonneur_libguides/blob/main/" + chemin[11:])
                self.end_headers()
                return
        if chemin.startswith("/resultats/") and chemin[11:] in FICHIERS_RESULTATS:
            fichier = moissonnage.DOSSIER_RESULTATS / chemin[11:]
            if fichier.exists():
                # Nom téléchargé précédé de la date du fichier (AAAA-MM-JJ, norme ISO 8601),
                # pour distinguer les moissonnages dans le dossier Téléchargements.
                date = datetime.fromtimestamp(fichier.stat().st_mtime).strftime("%Y-%m-%d")
                return self._envoyer(200, fichier.read_bytes(), TYPES_MIME[fichier.suffix], f"{date}_{fichier.name}")
        fichier = DOSSIER_INTERFACE / chemin.lstrip("/")
        if fichier.parent == DOSSIER_INTERFACE and fichier.is_file():
            return self._envoyer(200, fichier.read_bytes(), TYPES_MIME.get(fichier.suffix, "text/plain"))
        self._envoyer(404, b"Introuvable", "text/plain")

    def do_POST(self):
        if self.path == "/lancer":
            if etat["en_cours"]:
                return self._json({"erreur": "Un moissonnage est déjà en cours."}, 409)
            longueur = int(self.headers.get("Content-Length", 0))
            demande = json.loads(self.rfile.read(longueur) or "{}")
            sites = [s.strip() for s in demande.get("sites", []) if s.strip()]
            if not sites:
                return self._json({"erreur": "Aucune adresse de site."}, 400)
            arret.clear()
            etat.update(en_cours=True, termine=False)
            threading.Thread(target=moissonner, daemon=True,
                             args=(sites, demande.get("limite"))).start()
            return self._json({"ok": True})
        if self.path == "/supprimer":
            if etat["en_cours"]:
                return self._json({"erreur": "Arrêter le moissonnage avant de supprimer les résultats."}, 409)
            for nom in ["moissonnage.sqlite", *FICHIERS_RESULTATS]:
                (moissonnage.DOSSIER_RESULTATS / nom).unlink(missing_ok=True)
            etat["messages"].clear()
            etat["termine"] = False
            return self._json({"ok": True})
        if self.path == "/arreter":
            arret.set()
            return self._json({"ok": True})
        self._envoyer(404, b"Introuvable", "text/plain")


def main(port=8765):
    # Résultats existants : refaire les exportations, pour qu'ils suivent la version actuelle du programme.
    if BASE.exists():
        base = stockage.ouvrir(BASE)
        moissonnage.exporter(base)
        base.close()
    # Si le port est occupé, essayer les suivants.
    for essai in range(port, port + 20):
        try:
            serveur = ThreadingHTTPServer(("127.0.0.1", essai), Gestionnaire)
            break
        except OSError:
            continue
    adresse = f"http://127.0.0.1:{serveur.server_port}"
    print(f"Interface ouverte à l'adresse {adresse}")
    print("Pour arrêter le programme : fermer cette fenêtre, ou Ctrl+C.")
    webbrowser.open(adresse)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        arret.set()


if __name__ == "__main__":
    main()
