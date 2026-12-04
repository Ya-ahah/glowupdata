"""Moteur GlowUpData : lit un fichier, demande au modèle local, vérifie les liens par le calcul.

Confidentialité : le modèle ne reçoit que les noms de colonnes et 3 lignes d'exemple.
Il tourne sur la machine (Ollama). Les liens chiffrés sont vérifiés ici, sur le fichier entier.
"""
import csv, io, json, os, re, urllib.error, urllib.request, zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

MODELE = os.environ.get("GLOWUPDATA_MODELE", "ministral-3:8b")   # le seul endroit à changer pour un autre modèle
OLLAMA = "http://localhost:11434"
LIEN_PROJET = "https://github.com/Ya-ahah/glowupdata"   # adresse du dépôt, affichée en bas de chaque .meta.md
NB_EXEMPLES = 3
TAILLE_LOT = 12          # colonnes envoyées au modèle par appel (au-delà, la réponse peut être coupée)
ICI = Path(__file__).parent

CONSIGNE = """Tu es un documentaliste de données. On te donne les colonnes d'un fichier
et quelques valeurs d'exemple. Tu ne vois rien d'autre.
Pour chaque colonne, remplis les cases du gabarit. Règles :
- "sens" : une phrase simple, en français.
- Laisse une case vide ("" ou []) si tu n'es pas sûr. N'invente rien.
- "unite" : unité, devise, et HT ou TTC pour un prix.
- "valeurs_possibles" : seulement pour une colonne de codes (type code), avec les codes vus. Sinon [].
- "liens" : relie la colonne à une autre colonne du fichier quand c'est évident.
  identique = même information ; converti = même information dans une autre unité ;
  calcule_a_partir_de = se calcule avec d'autres colonnes (ex. un prix TTC à partir du HT et de la TVA) ;
  appartient_a = la valeur rattache la ligne à un groupe (ex. une catégorie, une marque).
- "nuances" : points d'attention courts (unités mélangées, codes sans légende...).
- "questions" : 1 à 4 questions simples pour un humain qui connaît ces données,
  seulement sur ce qui est vraiment incertain. Cherche d'abord les pièges listés dans les packs
  métier ci-dessous (« Pièges qui méritent une question ») : ce sont les doutes d'un expert.
  Une question peut regrouper plusieurs colonnes qui partagent le même doute (ex. tous les
  montants : HT ou TTC ?). Pour chacune, liste les colonnes concernées et propose 2 ou 3
  réponses courtes probables dans "choix" (ex. "HT", "TTC").
Les packs métier servent à comprendre ; n'affirme pas une règle du pack comme un fait du fichier."""

SCHEMA = {
    "type": "object",
    "properties": {
        "colonnes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "nom": {"type": "string"},
                "sens": {"type": "string"},
                "type": {"enum": ["texte", "nombre", "date", "code", "identifiant", "booléen"]},
                "unite": {"type": "string"},
                "valeurs_possibles": {"type": "array", "items": {"type": "string"}},
                "synonymes": {"type": "array", "items": {"type": "string"}},
                "liens": {"type": "array", "items": {
                    "type": "object",
                    "properties": {
                        "type": {"enum": ["identique", "converti", "calcule_a_partir_de", "appartient_a"]},
                        "vers": {"type": "string"}},
                    "required": ["type", "vers"]}},
            },
            "required": ["nom", "sens", "type", "unite", "valeurs_possibles", "synonymes", "liens"]}},
        "nuances": {"type": "array", "items": {"type": "string"}},
        "questions": {"type": "array", "items": {
            "type": "object",
            "properties": {"question": {"type": "string"},
                           "colonnes_concernees": {"type": "array", "items": {"type": "string"}},
                           "choix": {"type": "array", "items": {"type": "string"}}},
            "required": ["question", "colonnes_concernees", "choix"]}},
    },
    "required": ["colonnes", "nuances", "questions"],
}


# ---------- Lecture des fichiers (CSV, Excel, JSON, YAML, copier-coller ; sans rien installer) ----------

FORMATS = (".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".json", ".jsonl", ".ndjson", ".yaml", ".yml")


def decoder(brut):
    try:
        return brut.decode("utf-8-sig")
    except UnicodeDecodeError:
        return brut.decode("cp1252")


def aplatir(obj, prefixe=""):
    """{"prix": {"ht": 10}} -> {"prix.ht": "10"} ; les listes deviennent du texte."""
    sortie = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            sortie.update(aplatir(v, f"{prefixe}{k}." if not isinstance(v, (dict,)) else f"{prefixe}{k}."))
        return {k.rstrip("."): v for k, v in sortie.items()}
    if isinstance(obj, list):
        return {prefixe.rstrip(".") or "valeur": json.dumps(obj, ensure_ascii=False)}
    if obj is None:
        return {prefixe.rstrip(".") or "valeur": ""}
    if isinstance(obj, bool):
        return {prefixe.rstrip(".") or "valeur": "true" if obj else "false"}
    return {prefixe.rstrip(".") or "valeur": str(obj)}


def plus_grande_liste(obj):
    """Cherche la liste d'objets la plus longue (ex. {"commandes": [...]})."""
    meilleure = None
    if isinstance(obj, list) and obj and all(isinstance(x, dict) for x in obj):
        meilleure = obj
    enfants = obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else []
    for v in enfants:
        if isinstance(v, (dict, list)):
            l = plus_grande_liste(v)
            if l and (meilleure is None or len(l) > len(meilleure)):
                meilleure = l
    return meilleure


def objets_en_lignes(objets):
    plats = [aplatir(o) for o in objets]
    entete = list(dict.fromkeys(k for p in plats for k in p))
    return [entete] + [[p.get(k, "") for k in entete] for p in plats]


def lire_json_donnees(texte):
    texte = texte.strip()
    try:
        donnees = json.loads(texte)
    except json.JSONDecodeError:
        donnees = [json.loads(l) for l in texte.splitlines() if l.strip()]   # JSON Lines
    liste = plus_grande_liste(donnees)
    if liste is None:
        liste = [donnees] if isinstance(donnees, dict) else [{"valeur": x} for x in donnees]
    return objets_en_lignes(liste)


def scalaire_yaml(v):
    v = v.strip()
    if " #" in v:
        v = v.split(" #")[0].strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return "" if v in ("~", "null") else v


def lire_yaml_donnees(texte):
    """YAML simple : une liste d'éléments « - clé: valeur » (éventuellement sous une clé)."""
    try:
        import yaml                      # si PyYAML est installé, on s'en sert
        return objets_en_lignes(plus_grande_liste(yaml.safe_load(texte)) or [yaml.safe_load(texte)])
    except ImportError:
        pass
    objets, courant, indent_item = [], None, None
    for ligne in texte.splitlines():
        if not ligne.strip() or ligne.lstrip().startswith("#") or ligne.strip() == "---":
            continue
        retrait = len(ligne) - len(ligne.lstrip())
        contenu = ligne.strip()
        if contenu.startswith("- "):
            if indent_item is None:
                indent_item = retrait
            if retrait == indent_item:
                courant = {}
                objets.append(courant)
                contenu = contenu[2:]
        if courant is None or ":" not in contenu:
            continue
        cle, _, val = contenu.partition(":")
        courant[cle.strip().strip("\"'")] = scalaire_yaml(val)
    if not objets:
        raise ValueError("YAML non reconnu")
    return objets_en_lignes(objets)


def lire_fichier(chemin):
    """Renvoie (colonnes, lignes) avec toutes les lignes du fichier."""
    chemin = Path(chemin)
    ext = chemin.suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        lignes = lire_xlsx(chemin)
    else:
        texte = decoder(chemin.read_bytes())
        debut = texte.lstrip()[:1]
        if ext in (".json", ".jsonl", ".ndjson") or (ext == ".txt" and debut in "{["):
            lignes = lire_json_donnees(texte)
        elif ext in (".yaml", ".yml") or (ext == ".txt" and re.match(r"\s*(---\s*)?(\w+:\s*\n\s*)?- \w+\s*:", texte)):
            lignes = lire_yaml_donnees(texte)
        else:
            premiere = next((l for l in texte.splitlines() if l.strip()), "")
            try:
                sep = csv.Sniffer().sniff(premiere, delimiters=";,\t|").delimiter
            except csv.Error:
                sep = "\t" if "\t" in premiere else ","
            lignes = list(csv.reader(io.StringIO(texte), delimiter=sep))
    lignes = [l for l in lignes if any(c.strip() for c in l)]
    if not lignes:
        raise ValueError("Le fichier est vide.")
    entete = [c.strip() for c in lignes[0]]
    while entete and not entete[-1]:
        entete.pop()
    entete = [c or f"colonne_{i + 1}" for i, c in enumerate(entete)]
    corps = [(l + [""] * len(entete))[:len(entete)] for l in lignes[1:]]
    return entete, corps


NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def lire_xlsx(chemin):
    """Lecteur Excel minimal : première feuille, valeurs affichées simplifiées."""
    z = zipfile.ZipFile(chemin)
    # garde-fou « bombe zip » : un .xlsx minuscule qui se décompresse en dizaines de Go
    if sum(i.file_size for i in z.infolist()) > 1024 * 1024 * 1024 or len(z.infolist()) > 10000:
        raise ValueError("Fichier Excel trop gros une fois décompressé.")
    noms = z.namelist()

    def xml(nom):
        brut = z.read(nom)
        if b"<!DOCTYPE" in brut[:2000].upper() or b"<!ENTITY" in brut:
            raise ValueError("Fichier Excel suspect (entités XML).")   # un vrai .xlsx n'en contient jamais
        return ET.fromstring(brut)

    partages = []
    if "xl/sharedStrings.xml" in noms:
        for si in xml("xl/sharedStrings.xml").iter(NS + "si"):
            partages.append("".join(t.text or "" for t in si.iter(NS + "t")))
    # styles de date
    styles_date = set()
    if "xl/styles.xml" in noms:
        st = xml("xl/styles.xml")
        perso = {f.get("numFmtId"): f.get("formatCode", "") for f in st.iter(NS + "numFmt")}
        xfs = st.find(NS + "cellXfs")
        for i, xf in enumerate(xfs if xfs is not None else []):
            fid = xf.get("numFmtId", "0")
            code = re.sub(r'"[^"]*"|\[[^\]]*\]', "", perso.get(fid, "")).lower()
            if fid.isdigit() and (14 <= int(fid) <= 22 or 45 <= int(fid) <= 47) or (code and re.search(r"[dy]", code)):
                styles_date.add(i)
    wb = xml("xl/workbook.xml")
    feuille = wb.find(f"{NS}sheets/{NS}sheet")
    rid = feuille.get(NS_R + "id")
    rels = xml("xl/_rels/workbook.xml.rels")
    cible = next(r.get("Target") for r in rels if r.get("Id") == rid)
    cible = cible.lstrip("/") if cible.startswith("/") else "xl/" + cible
    lignes = []
    for row in xml(cible).iter(NS + "row"):
        cellules = {}
        for c in row.findall(NS + "c"):
            lettres = re.match(r"[A-Z]+", c.get("r", "A"))[0]
            idx = 0
            for ch in lettres:
                idx = idx * 26 + ord(ch) - 64
            t, v = c.get("t"), c.find(NS + "v")
            if t == "s":
                val = partages[int(v.text)] if v is not None else ""
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(NS + "t"))
            else:
                val = v.text if v is not None and v.text else ""
                if val and t not in ("str", "e", "b"):
                    try:
                        f = float(val)
                        if int(c.get("s", "0")) in styles_date and 0 < f < 2958466:
                            val = (date(1899, 12, 30) + timedelta(days=int(f))).isoformat()
                        else:
                            val = f"{f:.10g}"
                    except ValueError:
                        pass
            if not 1 <= idx <= 16384:            # Excel s'arrête à la colonne XFD
                raise ValueError("Référence de cellule Excel invalide.")
            cellules[idx - 1] = val
        if cellules:
            lignes.append([cellules.get(i, "") for i in range(max(cellules) + 1)])
    return lignes


# ---------- Modèle ----------

# Packs métier : un socle toujours chargé + des packs thématiques choisis selon les colonnes du fichier.
# Mots repérés dans les noms de colonnes (découpés sur _ - . espace) ; une seule occurrence suffit.
PACKS = {
    "commandes": r"ord|order|cde|commande|cmd|ln|line|item|ligne|qty|qte|state|status|statut|sts|guest|coupon|payment|paiement|rtn|return|retour|refund|cust|client|customer|chnl|channel|canal",
    "logistique": r"ship|shp|exped|livr|dlv|deliver|ful|fulfil|loc|pck|pickup|retrait|carrier|transporteur|trk|track|suivi|pkg|colis|sla|late|retard|wh|entrepot|warehouse|store|magasin|stock|stk|alloc|weight|poids",
    "finance": r"ca|rev|revenue|sales|total|subtotal|amt|amount|montant|mnt|marge|margin|mrg|gm|cogs|cost|cout|pa|discount|remise|curr|currency|devise|rate|eur|keur|k|price|prix|px|tax|ht|ttc|net|gross|brut",
    "tva": r"tax|tva|vat|ht|ttc|incl|excl|ctry|country|pays|zip|cp|currency|curr|devise|store|oss|ioss",
    "prix": r"px|price|prix|reco|comp|concurrent|idx|index|elast|psych|strat|rule|regle|promo|barre|msrp|original|min|max|valid",
    "catalogue": r"sku|ean|gtin\d*|isbn|ref|product|produit|prod|name|lbl|libelle|label|cat|categorie|category|brand|marque|famille|family|variant|taille|size|couleur|color|weight|poids|dim|virtual|type",
    "dates": r"date|dt|ts|time|at|heure|jour|day|created|updated|crt|prm|valid|from|to|run|semaine|week|mois|month",
}
BUDGET_PACKS = 9000      # caractères max pour les packs thématiques (le contexte du modèle est limité)
MAX_PACKS = 4            # au plus 4 packs par lot : un petit modèle comprend mieux un contexte ciblé


def choisir_packs(colonnes, exemples=()):
    """Renvoie les noms des packs utiles, du plus pertinent au moins pertinent, dans la limite du budget."""
    mots = [m for c in colonnes for m in re.split(r"[_\-.\s]+|(?<=[a-z])(?=[A-Z])", c.lower()) if m]
    score = {nom: sum(1 for m in mots if re.fullmatch(motif, m)) for nom, motif in PACKS.items()}
    valeurs = " ".join(v for l in exemples for v in l)
    if re.search(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}", valeurs):
        score["dates"] += 2                      # des dates dans les valeurs, même si le nom ne le dit pas
    if re.search(r"\b(EUR|CHF|GBP|USD)\b", valeurs):
        score["finance"] += 1
        score["tva"] += 1
    choisis, taille = [], 0
    for nom in sorted(score, key=lambda n: -score[n]):
        f = ICI / "packs" / f"{nom}.md"
        if score[nom] < 2 or not f.exists() or len(choisis) >= MAX_PACKS:
            continue
        t = len(f.read_text(encoding="utf-8"))
        if taille + t <= BUDGET_PACKS:
            choisis.append(nom)
            taille += t
    return choisis


def charger_pack(packs=None):
    """Socle + packs choisis. Sans dossier packs/, on retombe sur l'ancien pack unique."""
    dossier = ICI / "packs"
    if os.environ.get("GLOWUPDATA_PACK") == "ancien" or not (dossier / "socle.md").exists():
        pack = ICI / "pack_ecommerce.md"
        return "\n\n" + pack.read_text(encoding="utf-8") if pack.exists() else ""
    textes = [(dossier / "socle.md").read_text(encoding="utf-8")]
    textes += [(dossier / f"{n}.md").read_text(encoding="utf-8") for n in (packs or [])]
    return "\n\n" + "\n\n".join(textes)


def echantillon(lignes):
    """3 lignes d'exemple, en préférant des lignes bien remplies."""
    pleines = sorted(lignes[:200], key=lambda l: -sum(1 for c in l if c.strip()))
    choisies = pleines[:NB_EXEMPLES]
    return sorted(choisies, key=lambda l: lignes.index(l))


def construire_demande(nom_fichier, colonnes, exemples, lot=None):
    t = [f"Fichier : {nom_fichier}", ""]
    if lot is not None and len(lot) < len(colonnes):
        t += ["Toutes les colonnes du fichier (pour le contexte et les liens) : " + ", ".join(colonnes), "",
              "Décris SEULEMENT les colonnes ci-dessous :", ""]
    t.append("Colonnes et valeurs d'exemple :")
    for i, col in enumerate(colonnes):
        if lot is None or col in lot:
            t.append(f"- {col} : {' | '.join(l[i] for l in exemples)}")
    return "\n".join(t)


def ollama_pret():
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
            modeles = [m["name"] for m in json.load(r).get("models", [])]
        return True, modeles
    except Exception:
        return False, []


def demander_au_modele(demande, packs=None):
    corps = json.dumps({
        "model": MODELE, "stream": False, "format": SCHEMA,
        # contexte élargi : par défaut Ollama coupe vers 4 000 jetons, ce qui tronque la réponse
        "options": {"temperature": 0.1, "num_ctx": 16384, "num_predict": 8192},
        "messages": [{"role": "system", "content": CONSIGNE + charger_pack(packs)},
                     {"role": "user", "content": demande}],
    }).encode()
    req = urllib.request.Request(OLLAMA + "/api/chat", corps, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as rep:
        return lire_json(json.load(rep)["message"]["content"])


JOURNAL = ICI / "journal"


def noter(titre, texte):
    """Garde une trace des réponses ratées du modèle, pour comprendre (dossier journal/, sur le Mac)."""
    try:
        JOURNAL.mkdir(exist_ok=True)
        with open(JOURNAL / "journal.txt", "a", encoding="utf-8") as f:
            f.write(f"\n===== {titre} =====\n{texte}\n")
    except Exception:
        pass


def reparer_json(texte):
    """Corrige les fautes courantes des petits modèles : balises ```, virgules en trop,
    clés sans guillemets, apostrophes à la place des guillemets."""
    t = texte.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    debut = t.find("{")
    if debut > 0:
        t = t[debut:]
    t = re.sub(r",\s*([}\]])", r"\1", t)                                  # virgule avant } ou ]
    t = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', t)    # clé sans guillemets
    t = re.sub(r"([{,]\s*)'([^'\"]*)'\s*:", r'\1"\2":', t)                 # clé entre apostrophes
    return t


def lire_json(texte):
    """Lit la réponse du modèle, la répare si besoin, et garde les colonnes complètes
    si elle est coupée en route. Lève ValueError si rien n'est récupérable."""
    for essai in (texte, reparer_json(texte)):
        try:
            res = json.loads(essai)
            if isinstance(res, dict):
                return res
        except json.JSONDecodeError:
            pass
    t = reparer_json(texte)
    debut = t.find("[", t.find('"colonnes"'))
    colonnes = []
    if debut >= 0:
        lecteur, i = json.JSONDecoder(), debut + 1
        while True:
            while i < len(t) and t[i] in " \n\r\t,":
                i += 1
            try:
                obj, i = lecteur.raw_decode(t, i)
            except json.JSONDecodeError:
                break
            if isinstance(obj, dict):
                colonnes.append(obj)
    if not colonnes:
        noter("réponse illisible", texte)
        raise ValueError("réponse du modèle illisible")
    noter("réponse réparée (colonnes complètes gardées)", texte)
    return {"colonnes": colonnes, "nuances": [], "questions": []}


def decrire_lot(nom, colonnes, exemples, lot, packs=None):
    """Un lot de colonnes : deux essais ; si la réponse est incomplète, on redemande les colonnes
    manquantes ; si ça échoue encore, on coupe le lot en deux."""
    vide = {"colonnes": [], "nuances": [], "questions": []}
    rep = None
    for _ in range(2):
        try:
            rep = demander_au_modele(construire_demande(nom, colonnes, exemples, lot), packs)
            if {c.get("nom") for c in rep.get("colonnes", [])} & set(lot):
                break
            rep = None
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            raise                      # Ollama injoignable : inutile d'insister
        except Exception as e:         # réponse illisible ou bizarre : on retente
            noter("lot en échec", f"{lot}\n{type(e).__name__} : {e}")
            rep = None
    if rep is None:
        if len(lot) <= 2:
            return vide          # colonnes laissées vides : une question sera posée
        m = len(lot) // 2
        rep = vide
        for moitie in (lot[:m], lot[m:]):
            r = decrire_lot(nom, colonnes, exemples, moitie, packs)
            rep = {k: rep[k] + r.get(k, []) for k in vide}
        return rep
    rep = {k: rep.get(k, []) for k in vide}
    vus = {c.get("nom") for c in rep["colonnes"]}
    manquantes = [c for c in lot if c not in vus]
    if manquantes:
        r = decrire_lot(nom, colonnes, exemples, manquantes, packs)
        rep = {k: rep[k] + r.get(k, []) for k in vide}
    return rep


# ---------- Garde-fous et vérification par le calcul ----------

def nettoyer(fiche, colonnes, exemples):
    vues, propres = set(), []
    for c in fiche.get("colonnes", []):
        if not isinstance(c, dict):
            continue
        for k, defaut in (("sens", ""), ("type", ""), ("unite", ""), ("valeurs_possibles", []),
                          ("synonymes", []), ("liens", [])):
            if not isinstance(c.get(k), type(defaut)):
                c[k] = defaut
        c["liens"] = [l for l in c["liens"] if isinstance(l, dict) and l.get("type") in
                      ("identique", "converti", "calcule_a_partir_de", "appartient_a")]
        if c.get("nom") in colonnes and c["nom"] not in vues:
            vues.add(c["nom"])
            i = colonnes.index(c["nom"])
            vus = [l[i] for l in exemples]
            # confidentialité : on ne garde des valeurs que pour un vrai code, qui se répète
            if c.get("type") != "code" or len(set(vus)) == len(vus):
                c["valeurs_possibles"] = []
            c["liens"] = [l for l in c.get("liens", []) if l.get("vers") in colonnes and l["vers"] != c["nom"]]
            propres.append(c)
    for nom in colonnes:
        if nom not in vues:
            propres.append({"nom": nom, "sens": "", "type": "", "unite": "",
                            "valeurs_possibles": [], "synonymes": [], "liens": []})
    propres.sort(key=lambda c: colonnes.index(c["nom"]))
    fiche["colonnes"] = propres
    qs = []
    for q in fiche.get("questions", []):
        if not isinstance(q, dict) or not isinstance(q.get("question"), str):
            continue
        q["colonnes_concernees"] = [n for n in q.get("colonnes_concernees") or [] if isinstance(n, str)]
        q["choix"] = [c for c in q.get("choix") or [] if isinstance(c, str)]
        q["colonnes_concernees"] = [n for n in dict.fromkeys(q.get("colonnes_concernees", [])) if n in colonnes]
        q["choix"] = [c for c in q.get("choix", []) if c.strip()][:3]
        if q["colonnes_concernees"] and q.get("question", "").strip():
            qs.append(q)
    couvertes = {n for q in qs for n in q["colonnes_concernees"]}
    for c in propres:                     # colonne sans sens et sans question : on demande directement
        if not c["sens"].strip() and c["nom"] not in couvertes:
            qs.append({"question": f"Que contient la colonne « {c['nom']} » ?",
                       "colonnes_concernees": [c["nom"]], "choix": []})
    fiche["questions"] = qs
    fiche["nuances"] = [n for n in fiche.get("nuances", []) if isinstance(n, str)]
    return fiche


def nombre(texte):
    t = texte.strip().replace(" ", "").replace(" ", "")
    if not t:
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


def verifier_liens(fiche, colonnes, lignes):
    """Les liens identique / converti / calculé sont cherchés et prouvés ici, sur TOUTES les lignes.
    Le modèle ne fournit que les liens « appartient à »."""
    def proche(a, b):
        return abs(a - b) <= max(0.015, 0.002 * abs(b))

    num = {}
    for i, nom in enumerate(colonnes):
        v = [nombre(l[i]) if l[i].strip() else "vide" for l in lignes]
        remplies = [x for x in v if x != "vide"]
        if len(remplies) >= 2 and None not in remplies and len(set(remplies)) > 1:
            num[nom] = v

    court = {n: v[:40] for n, v in num.items()}   # tri rapide sur 40 lignes avant la preuve complète

    def paires(*noms, source=None):
        source = source or num
        return [t for t in zip(*(source[n] for n in noms)) if "vide" not in t]

    formules = [lambda a, b: a * b, lambda a, b: a + b,
                lambda a, b: a * (1 + b / 100), lambda a, b: a * (1 - b / 100)]

    def tient(f, r, x, z, source=None):
        t = paires(x, z, r, source=source)
        return len(t) >= 2 and all(proche(f(a, b), c) for a, b, c in t)

    trouves = {nom: [] for nom in colonnes}
    noms = list(num)
    for r in noms:
        for x in noms:
            for z in noms:
                if len({r, x, z}) < 3:
                    continue
                for f in formules:
                    if tient(f, r, x, z, court) and tient(f, r, x, z):   # tri rapide, puis preuve sur tout
                        deja = {l["vers"] for l in trouves[r]}
                        for src in (x, z):
                            if src not in deja:
                                trouves[r].append({"type": "calcule_a_partir_de", "vers": src, "preuve": "calcul"})
                        break
        for x in noms:
            if x != r:
                p = paires(r, x)
                ratios = {round(a / b, 6) for a, b in p if b}
                if len(p) >= 2 and len(ratios) == 1 and list(ratios)[0] in (1000.0, 0.001, 100.0, 0.01):
                    trouves[r].append({"type": "converti", "vers": x, "preuve": "calcul"})
    for i, r in enumerate(colonnes):
        vr = [l[i].strip() for l in lignes]
        if len(set(vr) - {""}) < 2:
            continue
        for j, x in enumerate(colonnes):
            if x != r and [l[j].strip() for l in lignes] == vr:
                trouves[r].append({"type": "identique", "vers": x, "preuve": "calcul"})

    appart = {(c["nom"], l["vers"]) for c in fiche["colonnes"] for l in c["liens"] if l["type"] == "appartient_a"}
    for c in fiche["colonnes"]:
        a_garder = [dict(l, preuve="ia") for l in c["liens"]
                    if l["type"] == "appartient_a" and (l["vers"], c["nom"]) not in appart]
        c["liens"] = trouves[c["nom"]] + a_garder
    return fiche


def analyser(chemin, nom_affiche=None, progres=None):
    nom = nom_affiche or Path(chemin).name
    colonnes, lignes = lire_fichier(chemin)
    exemples = echantillon(lignes)
    lots = [colonnes[i:i + TAILLE_LOT] for i in range(0, len(colonnes), TAILLE_LOT)]
    brut = {"colonnes": [], "nuances": [], "questions": []}
    packs_utilises = []
    for n, lot in enumerate(lots, 1):
        if progres:
            progres(n, len(lots))
        # packs choisis selon les colonnes du lot (et leurs valeurs d'exemple)
        idx = [colonnes.index(c) for c in lot]
        packs = choisir_packs(lot, [[l[i] for i in idx] for l in exemples])
        packs_utilises += [p for p in packs if p not in packs_utilises]
        rep = decrire_lot(nom, colonnes, exemples, lot, packs)
        for k in brut:
            brut[k] += [x for x in rep.get(k, []) if k != "colonnes" or x.get("nom") in lot]
    fiche = nettoyer(brut, colonnes, exemples)
    fiche = verifier_liens(fiche, colonnes, lignes)
    for c in fiche["colonnes"]:
        c["confiance"] = "devine_ia"
    fiche["source"] = nom
    fiche["nb_lignes"] = len(lignes)
    fiche["modele"] = MODELE
    fiche["packs"] = ["ancien"] if os.environ.get("GLOWUPDATA_PACK") == "ancien" else ["socle"] + packs_utilises
    fiche["reponses"] = []
    return fiche


# ---------- Écriture du fichier .meta.md ----------

TYPES_LIEN = ("identique", "converti", "calcule_a_partir_de", "appartient_a")
CONFIANCES = ("prouve_calcul", "confirme_humain", "devine_ia")


def y(texte):
    """Texte entre guillemets, échappé : une valeur ne peut pas casser l'en-tête YAML."""
    return json.dumps(str(texte if texte is not None else ""), ensure_ascii=False)


def ligne(texte):
    """Une seule ligne de texte (pas de saut de ligne qui ferait croire à une nouvelle section)."""
    return re.sub(r"\s+", " ", str(texte if texte is not None else "")).strip()


def liste(v):
    return [x for x in v if isinstance(x, (str, int, float))] if isinstance(v, list) else []


def ecrire_markdown(fiche, score=None):
    l = ["---", f"source: {y(fiche['source'])}"]
    if isinstance(score, (int, float)) and not isinstance(score, bool):
        l.append(f"score_ai_ready: {max(0, min(100, int(score)))}")
    l.append("colonnes:")
    for c in fiche["colonnes"]:
        l += [f"  - nom: {y(c['nom'])}", f"    sens: {y(c.get('sens', ''))}", f"    type: {y(c.get('type', ''))}",
              f"    unite: {y(c.get('unite', ''))}",
              f"    valeurs_possibles: [{', '.join(y(v) for v in liste(c.get('valeurs_possibles')))}]",
              f"    synonymes: [{', '.join(y(s) for s in liste(c.get('synonymes')))}]"]
        conf_col = c.get("confiance") if c.get("confiance") in CONFIANCES else "devine_ia"
        liens = [x for x in (c.get("liens") or []) if isinstance(x, dict) and x.get("type") in TYPES_LIEN]
        if liens:
            l.append("    liens:")
            for lien in liens:
                conf = "prouve_calcul" if lien.get("preuve") == "calcul" else conf_col
                l += [f"      - type: {lien['type']}", f"        vers: {y(lien.get('vers'))}", f"        confiance: {conf}"]
        else:
            l.append("    liens: []")
        l.append(f"    confiance: {conf_col}")
    l += ["---", "", "## Nuances"] + [f"- {ligne(n)}" for n in liste(fiche.get("nuances"))]
    reponses = [r for r in (fiche.get("reponses") or []) if isinstance(r, dict)]
    if reponses:
        l += ["", "## Confirmé par un humain"]
        l += [f"- {ligne(r.get('question'))} → {ligne(r.get('reponse'))} _(colonnes : {ligne(', '.join(liste(r.get('colonnes'))))})_"
              for r in reponses]
    restantes = [q for q in (fiche.get("questions") or []) if isinstance(q, dict) and not q.get("traitee")]
    if restantes:
        l += ["", "## Questions de doute"]
        l += [f"- {ligne(q.get('question'))} _(colonnes : {ligne(', '.join(liste(q.get('colonnes_concernees'))))})_"
              for q in restantes]
    l += ["", "---", f"_Fait avec [GlowUpData]({LIEN_PROJET}), gratuit et open source._"]
    return "\n".join(l) + "\n"
