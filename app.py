"""GlowUpData : prototype local. Lance un petit serveur sur ton Mac et ouvre la page dans ton navigateur.

Lancement :  python3 app.py   (ou double-clic sur « Lancer GlowUpData.command »)
Rien n'est installé, rien ne sort de la machine : la page, le moteur et le modèle (Ollama) sont locaux.
"""
import glob, hashlib, json, re, secrets, shutil, subprocess, sys, tempfile, threading, time, traceback, urllib.error, urllib.parse, uuid, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

import moteur

ICI = Path(__file__).parent
PORT = 4317
ADRESSE = f"http://127.0.0.1:{PORT}/"
# Sécurité : seule la page servie ici peut appeler l'API (jeton tiré au hasard à chaque lancement,
# et contrôle de l'adresse demandée, contre les pages web malveillantes et le « DNS rebinding »).
JETON = secrets.token_urlsafe(32)
HOTES_OK = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ORIGINES_OK = {f"http://{h}" for h in HOTES_OK}
TAILLE_MAX = 200 * 1024 * 1024     # 200 Mo par fichier déposé
SIGNATURE = "Fait avec [GlowUpData]"  # repère une fiche écrite par GlowUpData (on n'écrase jamais un autre fichier)
DOSSIER_SECOURS = ICI / "fiches"
PROGRES = {"lot": 0, "lots": 0}
SESSIONS = {}          # id -> chemin du .meta.md
EXEMPLES = {"produits": ICI / "exemples" / "produits_exemple.csv",
            "commandes": ICI / "exemples" / "commandes_exemple.csv"}
FORMATS = moteur.FORMATS


def empreinte(octets):
    return hashlib.sha256(octets).hexdigest()


def nom_sur(nom):
    """Garde seulement le nom du fichier : pas de dossier, pas de « .. », pas de caractères de contrôle."""
    nom = re.sub(r"[\x00-\x1f\x7f/\\:]", "_", Path(nom.replace("\\", "/")).name).strip()
    return nom if nom and nom not in (".", "..") else "fichier.csv"


def peut_ecrire(meta):
    """On écrit la fiche seulement si la place est libre, ou si c'est déjà une fiche GlowUpData."""
    if meta.is_symlink():
        return False
    if not meta.exists():
        return True
    try:
        texte = meta.read_text(encoding="utf-8", errors="ignore")
        # fiche GlowUpData : signature en bas, ou en-tête des toutes premières versions
        return meta.is_file() and (SIGNATURE in texte[-400:] or texte.startswith('---\nsource: "'))
    except OSError:
        return False


def retrouver_original(nom, octets):
    """Le navigateur ne donne pas le dossier du fichier déposé : on le retrouve sur le Mac
    (Spotlight, puis Bureau / Téléchargements / Documents), par nom ET contenu identique."""
    cible, taille = empreinte(octets), len(octets)
    candidats = []
    try:
        sortie = subprocess.run(["mdfind", "-name", nom], capture_output=True, text=True, timeout=10).stdout
        candidats += [Path(p) for p in sortie.splitlines()]
    except Exception:
        pass
    for base in ("Desktop", "Downloads", "Documents"):
        racine = Path.home() / base
        for profondeur in ("", "*/", "*/*/", "*/*/*/"):
            try:
                candidats += list(racine.glob(profondeur + glob.escape(nom)))
            except Exception:
                pass
    bons = []
    for p in dict.fromkeys(candidats):
        try:
            if (p.name == nom and p.is_file() and not p.is_symlink() and p.stat().st_size == taille
                    and empreinte(p.read_bytes()) == cible):
                bons.append(p)
        except Exception:
            pass
    return max(bons, key=lambda p: p.stat().st_mtime) if bons else None


def chemin_meta(source):
    return source.with_name(source.stem + ".meta.md")


def preparer_ollama():
    pret, modeles = moteur.ollama_pret()
    if not pret and sys.platform == "darwin":
        subprocess.run(["open", "-a", "Ollama"], capture_output=True)
        for _ in range(20):
            time.sleep(1)
            pret, modeles = moteur.ollama_pret()
            if pret:
                break
    if not pret:
        return "Ollama ne répond pas. Ouvre l'application Ollama, puis réessaie."
    if not any(m == moteur.MODELE or m.split(":")[0] == moteur.MODELE for m in modeles):
        return f"Le modèle {moteur.MODELE} n'est pas installé dans Ollama."
    return None


class TropGros(Exception):
    pass


class Page(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def envoyer(self, code, corps, type_="application/json; charset=utf-8"):
        if not isinstance(corps, bytes):
            corps = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        if type_.startswith("text/html"):
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                             "style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; "
                             "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(corps)

    def lire_corps(self):
        try:
            taille = int(self.headers.get("Content-Length", 0))
        except ValueError:
            taille = -1
        if not 0 <= taille <= TAILLE_MAX:
            raise TropGros()
        return self.rfile.read(taille)

    def autorise(self):
        """Refuse tout appel qui ne vient pas de la page GlowUpData elle-même."""
        if self.headers.get("Host") not in HOTES_OK:
            return False
        origine = self.headers.get("Origin")
        if origine is not None and origine not in ORIGINES_OK:
            return False
        if self.path.startswith("/api/"):
            return secrets.compare_digest(self.headers.get("X-Jeton", ""), JETON)
        return True

    def do_GET(self):
        if not self.autorise():
            return self.envoyer(403, {"erreur": "refusé"})
        if self.path in ("/", "/index.html") or self.path.startswith("/#"):
            page = (ICI / "index.html").read_text(encoding="utf-8").replace("__JETON__", JETON)
            self.envoyer(200, page.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/api/fichier?id="):
            ident = self.path.split("=", 1)[1]
            if ident not in SESSIONS:
                return self.envoyer(404, {"erreur": "introuvable"})
            self.envoyer(200, SESSIONS[ident].read_bytes(), "text/plain; charset=utf-8")
        elif self.path == "/api/progression":
            self.envoyer(200, PROGRES)
        elif self.path == "/api/etat":
            pret, modeles = moteur.ollama_pret()
            self.envoyer(200, {"ollama": pret, "modele": moteur.MODELE})
        else:
            self.envoyer(404, {"erreur": "introuvable"})

    def do_POST(self):
        if not self.autorise():
            return self.envoyer(403, {"erreur": "refusé"})
        try:
            if self.path == "/api/analyser":
                self.analyser()
            elif self.path == "/api/enregistrer":
                d = json.loads(self.lire_corps())
                chemin = SESSIONS[d["id"]]
                if not peut_ecrire(chemin):
                    return self.envoyer(409, {"erreur": f"{chemin.name} a été remplacé par un autre fichier : je n'y touche pas."})
                chemin.write_text(moteur.ecrire_markdown(d["fiche"], d.get("score")), encoding="utf-8")
                self.envoyer(200, {"ok": True})
            elif self.path == "/api/integrer":
                d = json.loads(self.lire_corps())
                self.envoyer(200, {"colonnes": integrer_reponse(d)})
            elif self.path == "/api/montrer":
                d = json.loads(self.lire_corps())
                subprocess.run(["open", "-R", str(SESSIONS[d["id"]])], capture_output=True)
                self.envoyer(200, {"ok": True})
            else:
                self.envoyer(404, {"erreur": "introuvable"})
        except TropGros:
            self.envoyer(413, {"erreur": "Fichier trop gros : GlowUpData lit jusqu'à 200 Mo."})
        except Exception as e:
            moteur.noter("erreur", traceback.format_exc())
            if isinstance(e, (urllib.error.URLError, ConnectionError, TimeoutError)):
                msg = "Ollama ne répond pas. Ouvre l'application Ollama, puis réessaie."
            else:
                msg = "Petit raté de mon côté. Réessaie : si ça recommence, le détail est noté dans le dossier journal."
            self.envoyer(500, {"erreur": msg})

    def analyser(self):
        exemple = self.headers.get("X-Exemple")
        if exemple:
            if exemple not in EXEMPLES:
                return self.envoyer(404, {"erreur": "introuvable"})
            source = EXEMPLES[exemple]
            nom, original = source.name, source
            return self.analyser_source(source, nom, original)
        else:
            nom = nom_sur(urllib.parse.unquote(self.headers.get("X-Nom", "fichier.csv")))
            colle = self.headers.get("X-Colle") == "1"
            if colle:
                nom = time.strftime("donnees_collees_%Y-%m-%d_%Hh%M.txt")
            elif not nom.lower().endswith(FORMATS):
                ext = Path(nom).suffix.lower()
                msg = ("Le PDF arrive plus tard. " if ext == ".pdf" else
                       "Ce vieux format Excel n'est pas lu : enregistre-le en .xlsx. " if ext == ".xls" else "")
                return self.envoyer(400, {"erreur": f"{nom} : {msg}Je lis le CSV, l'Excel (.xlsx), le JSON, le YAML et le texte collé."})
            octets = self.lire_corps()
            original = None if colle else retrouver_original(nom, octets)
            temporaire = Path(tempfile.mkdtemp(prefix="glowupdata-"))
            source = temporaire / nom
            source.write_bytes(octets)
            del octets
        try:
            self.analyser_source(source, nom, original)
        finally:
            shutil.rmtree(temporaire, ignore_errors=True)   # la copie de travail ne traîne pas sur le disque

    def analyser_source(self, source, nom, original):
        try:
            colonnes, _ = moteur.lire_fichier(source)
            assert len(colonnes) >= 1
            if len(colonnes) > 500:
                return self.envoyer(400, {"erreur": f"{nom} a {len(colonnes)} colonnes : GlowUpData en lit 500 au plus."})
        except Exception:
            moteur.noter("lecture impossible", f"{nom}\n{traceback.format_exc()}")
            return self.envoyer(400, {"erreur": f"Je n'arrive pas à lire {nom}. Il me faut un tableau : une ligne d'en-tête, puis une ligne par élément."})
        probleme = preparer_ollama()
        if probleme:
            return self.envoyer(503, {"erreur": probleme})
        PROGRES.update(lot=0, lots=0)
        fiche = moteur.analyser(source, nom, lambda n, t: PROGRES.update(lot=n, lots=t))
        meta = chemin_meta(original) if original else None
        if meta is None or not peut_ecrire(meta):
            DOSSIER_SECOURS.mkdir(exist_ok=True)
            meta = chemin_meta(DOSSIER_SECOURS / nom)
            original = None
            if not peut_ecrire(meta):
                meta = meta.with_name(f"{Path(nom).stem}_{time.strftime('%Y%m%d-%H%M%S')}.meta.md")
        meta.write_text(moteur.ecrire_markdown(fiche), encoding="utf-8")
        ident = uuid.uuid4().hex
        SESSIONS[ident] = meta
        self.envoyer(200, {"id": ident, "fiche": fiche, "meta": meta.name,
                           "dossier": str(meta.parent).replace(str(Path.home()), "~"),
                           "a_cote": bool(original)})


SCHEMA_MAJ = {"type": "object", "properties": {"colonnes": {"type": "array", "items": {
    "type": "object", "properties": {"nom": {"type": "string"}, "sens": {"type": "string"},
                                     "unite": {"type": "string"}},
    "required": ["nom", "sens", "unite"]}}}, "required": ["colonnes"]}


def integrer_reponse(d):
    """Après une réponse humaine, le modèle réécrit le sens et l'unité des colonnes concernées.
    Il ne reçoit que la question, la réponse et la fiche de ces colonnes (pas de données)."""
    cols = [{"nom": c["nom"], "sens": c.get("sens", ""), "unite": c.get("unite", "")} for c in d["colonnes"]]
    demande = (f"Question posée : {d['question']}\nRéponse de la personne qui connaît les données : {d['reponse']}\n\n"
               f"Fiches actuelles : {json.dumps(cols, ensure_ascii=False)}\n\n"
               "Réécris le sens (une phrase simple) et l'unité de ces colonnes pour qu'ils tiennent compte "
               "de la réponse. Garde ce qui reste vrai. Ne change pas les noms.")
    import urllib.request
    corps = json.dumps({"model": moteur.MODELE, "stream": False, "format": SCHEMA_MAJ,
                        "options": {"temperature": 0.1, "num_ctx": 8192},
                        "messages": [{"role": "user", "content": demande}]}).encode()
    req = urllib.request.Request(moteur.OLLAMA + "/api/chat", corps, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as rep:
        try:
            res = moteur.lire_json(json.load(rep)["message"]["content"])
        except ValueError:
            return []
    noms = {c["nom"] for c in cols}
    return [c for c in res.get("colonnes", []) if isinstance(c, dict) and c.get("nom") in noms]


def main():
    try:
        serveur = ThreadingHTTPServer(("127.0.0.1", PORT), Page)
    except OSError:
        # une ancienne version tourne encore : on l'arrête pour lancer la nouvelle
        print("J'arrête l'ancienne version de GlowUpData…")
        try:
            pids = subprocess.run(["lsof", "-ti", f"tcp:{PORT}", "-sTCP:LISTEN"],
                                  capture_output=True, text=True).stdout.split()
            for pid in pids:
                # on n'arrête que GlowUpData (app.py lancé par Python), jamais un autre programme
                cmd = subprocess.run(["ps", "-o", "command=", "-p", pid], capture_output=True, text=True).stdout
                if pid.isdigit() and "python" in cmd.lower() and "app.py" in cmd:
                    subprocess.run(["kill", pid])
        except Exception:
            pass
        time.sleep(1.5)
        try:
            serveur = ThreadingHTTPServer(("127.0.0.1", PORT), Page)
        except OSError:
            print("Impossible de lancer GlowUpData : ferme les autres fenêtres du Terminal et réessaie.")
            return
    threading.Timer(0.8, lambda: webbrowser.open(ADRESSE)).start()
    threading.Thread(target=preparer_ollama, daemon=True).start()   # réveille Ollama en avance
    print(f"GlowUpData est ouvert dans ton navigateur : {ADRESSE}")
    print("Pour arrêter : ferme cette fenêtre.")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
