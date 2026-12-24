"""Run every step: new images, tank levels, official stock, forecast, map.

The last line says if the map changed: MAP_CHANGED or MAP_SAME.
The line before lists the recent photos the map needs, in map/images.
"""
import hashlib
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAP_DATA = ROOT / "map/data.json"


def fingerprint():
    return hashlib.sha256(MAP_DATA.read_bytes()).hexdigest() if MAP_DATA.exists() else ""


before = fingerprint()
start = (date.today() - timedelta(days=45)).isoformat()
for step in (["download_images.py", "--start", start], ["measure_tanks.py"],
             ["get_stock.py"], ["forecast.py"], ["build_map.py"]):
    print("==", step[0], flush=True)
    subprocess.run([sys.executable, str(ROOT / "code" / step[0]), *step[1:]], check=True, cwd=ROOT)
print("RECENT_PHOTOS", *sorted(p.name for p in (ROOT / "map/images").glob("*.jpg") if p.stem >= start))
print("MAP_CHANGED" if fingerprint() != before else "MAP_SAME")
