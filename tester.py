"""Test du moteur sans la page : analyse tous les fichiers du dossier exemples/ et affiche un résumé.
Usage : python3 tester.py   (ou : python3 tester.py exemples/mon_fichier.csv)"""
import sys, time, traceback
from pathlib import Path
import moteur

fichiers = [Path(a) for a in sys.argv[1:]] or sorted((Path(__file__).parent / "exemples").glob("*.csv"))
for f in fichiers:
    t = time.time()
    try:
        fiche = moteur.analyser(f, progres=lambda n, tot: print(f"  {f.name} : lot {n}/{tot}", flush=True))
        vides = [c["nom"] for c in fiche["colonnes"] if not c["sens"]]
        liens = sum(1 for c in fiche["colonnes"] for l in c["liens"] if l.get("preuve") == "calcul")
        print(f"OK   {f.name} : {len(fiche['colonnes'])} colonnes, {len(vides)} sans sens, "
              f"{liens} liens prouvés, {len(fiche['questions'])} questions, {time.time() - t:.0f} s", flush=True)
    except Exception:
        print(f"ÉCHEC {f.name} :\n{traceback.format_exc()}", flush=True)
