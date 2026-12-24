"""Mise à jour complète : nouvelles images, mesures, stock officiel, données de la page.

La dernière ligne affichée dit si les données de la page ont changé : PAGE_CHANGEE ou PAGE_IDENTIQUE.
L'avant-dernière donne les photos récentes que la page doit avoir, dans visualiseur/images.
Les bibliothèques de requirements.txt doivent être installées.
"""
import hashlib
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

D = Path(__file__).resolve().parent
DONNEES = D / "visualiseur/donnees.json"


def empreinte():
    return hashlib.sha256(DONNEES.read_bytes()).hexdigest() if DONNEES.exists() else ""


avant = empreinte()
debut = (date.today() - timedelta(days=45)).isoformat()
for etape in (["recuperer_images.py", "--debut", debut], ["mesurer_ombres.py"],
              ["comparer_stock.py"], ["prevision.py"], ["preparer_visualiseur.py"]):
    print("==", etape[0], flush=True)
    subprocess.run([sys.executable, str(D / "code" / etape[0]), *etape[1:]], check=True, cwd=D)
photos = sorted(p.name for p in (D / "visualiseur/images").glob("*.jpg") if p.stem >= debut)
print("PHOTOS_RECENTES", *photos)
print("PAGE_CHANGEE" if empreinte() != avant else "PAGE_IDENTIQUE")
