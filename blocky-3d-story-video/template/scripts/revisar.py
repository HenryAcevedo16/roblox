"""Revision automatica del storyboard. Se corre antes de crear el video.

uso: python scripts/revisar.py projects/<nombre> out/<nombre>_board
     python scripts/revisar.py projects/<nombre>          (solo lugares y camara, antes de dibujar cuadros)

Lee projects/<nombre>/board_labels.json (lugar, duracion y camara de cada plano) y un cuadro por plano.
Sale con codigo 1 si hay FALLOS. No juzga lo que hay que mirar con los ojos (ver SKILL.md, "Revision")."""
import json, re, sys
from pathlib import Path
import cv2
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
proj = Path(sys.argv[1])
board = Path(sys.argv[2]) if len(sys.argv) > 2 else None
labels = json.loads((proj / "board_labels.json").read_text(encoding="utf-8"))
frames = sorted(board.glob("*.jp*g"), key=lambda p: int(re.findall(r"\d+", p.stem)[-1])) if board else []
if board and len(frames) != len(labels):
    sys.exit(f"FALLO: hay {len(frames)} cuadros y {len(labels)} planos; renderiza el storyboard completo")

fallos = []
total = sum(s["dur"] for s in labels)
place = lambda s: re.sub(r"^(fire|water|night|day)(?=[A-Z])", "", s.get("place") or s["set"]).lower()

# 1. un mismo lugar no puede comerse el video
por_lugar = {}
for s in labels:
    por_lugar[place(s)] = por_lugar.get(place(s), 0) + s["dur"]
for lugar, seg in sorted(por_lugar.items(), key=lambda x: -x[1]):
    if seg / total > 0.5:
        fallos.append(f"El lugar '{lugar}' ocupa {seg / total:.0%} del video (maximo 50 %). Lleva escenas a otros lugares.")

# 1b. variedad de lugares
minimo = 4 if total >= 90 else 3 if total >= 45 else 2
if len(por_lugar) < minimo:
    fallos.append(f"Solo hay {len(por_lugar)} lugares distintos; un video de {total:.0f} s necesita al menos {minimo}.")

# 2. tramos largos sin cambiar de lugar
ini = 0
for i in range(1, len(labels) + 1):
    if i == len(labels) or place(labels[i]) != place(labels[ini]):
        seg = sum(s["dur"] for s in labels[ini:i])
        if seg > 12:
            fallos.append(f"Planos {labels[ini]['n']} a {labels[i - 1]['n']}: {seg:.0f} s seguidos en '{place(labels[ini])}' (maximo 12 s).")
        ini = i

# 3. planos seguidos casi iguales (se ignora la franja del subtitulo)
def mini(p):
    g = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, (90, 120), interpolation=cv2.INTER_AREA).astype(np.float32)
    return np.concatenate([g[:74], g[90:]])

m = [mini(p) for p in frames]
iguales = [float(np.abs(m[i] - m[i - 1]).mean()) < 9.0 for i in range(1, len(m))]
i = 0
while i < len(iguales):
    j = i
    while j < len(iguales) and iguales[j]:
        j += 1
    if j - i >= 2:
        fallos.append(f"Planos {labels[i]['n']} a {labels[j]['n']}: casi la misma imagen. Cambia encuadre o accion.")
    i = j + 1

# 4. el inicio no puede ser un plano abierto y lejano
if labels[0]["camera"].startswith(("wide", "very wide")):
    fallos.append("El plano 1 es abierto y lejano. Empieza con un primer plano o plano medio y con algo pasando.")

for lugar, seg in sorted(por_lugar.items(), key=lambda x: -x[1]):
    print(f"lugar {lugar:<14} {seg:6.1f} s  {seg / total:5.0%}")
for f in fallos:
    print("FALLO:", f)
print("OK: sin fallos automaticos" if not fallos else f"{len(fallos)} fallos")
sys.exit(1 if fallos else 0)
