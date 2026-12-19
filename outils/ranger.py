#!/usr/bin/env python3
"""File events according to the pass-1 analysis (results/lot_*.json). usage: ranger.py [--dry]"""
import json, glob, os, shutil, sys, re

DRY = "--dry" in sys.argv
CLE = os.environ.get("TRI_CLE", "/media/" + os.environ.get("USER", "") + "/TESLADRIVE")  # root of the USB drive
S = os.environ["TRI_TRAVAIL"]  # working directory (analysis results)
SC = os.environ.get("TRI_SOURCE", os.path.join(CLE, "TeslaCam/SavedClips"))
T = os.environ.get("TRI_DEST", os.path.join(CLE, "Tri"))
CAMS = {"front", "back", "left_repeater", "right_repeater", "left_pillar", "right_pillar"}

def act(fn, *a):
    print(("DRY " if DRY else "") + fn.__name__, *[os.path.relpath(x, CLE) if isinstance(x, str) and x.startswith(CLE) else x for x in a])
    if not DRY:
        fn(*a)

def slug(s):
    s = re.sub(r"[^a-z0-9_]+", "_", s.lower()).strip("_")
    return s[:60] or "evenement"

results = []
for f in sorted(glob.glob(f"{S}/results/lot_*.json")):
    results += json.load(open(f))

done = 0
problems = []
for r in results:
    ev = r["event"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d", str(ev)):
        problems.append(f"{ev}: nom de séquence inattendu, ignoré"); done += 1; continue
    src = os.path.join(SC, ev)
    if not os.path.isdir(src):
        problems.append(f"{ev}: dossier absent (déjà rangé ?)"); done += 1; continue
    files = sorted(os.listdir(src))
    if r.get("found") and r.get("events"):
        moved = set(); dst_prev = {}
        for e in r["events"]:
            name = f"{ev[:10]}_{slug(e['name'])}"
            dst = os.path.join(T, "evenements", name); k = 2
            while os.path.exists(dst) and not DRY:
                dst = os.path.join(T, "evenements", f"{name}_{k}"); k += 1
            act(os.makedirs, dst)
            want = []
            for clip in e["clips"]:
                for cam in e["cams"]:
                    if cam not in CAMS:
                        problems.append(f"{ev}: caméra inconnue {cam}"); continue
                    m = [x for x in files if x.endswith(f"_{clip}-{cam}.mp4")]
                    if not m:
                        problems.append(f"{ev}: fichier introuvable clip {clip} cam {cam}")
                    want += m
            for x in want:
                if x in moved:  # already used by another event of the same sequence
                    act(shutil.copy, os.path.join(dst_prev[x], x), dst)
                else:
                    act(shutil.move, os.path.join(src, x), dst)
                    moved.add(x); dst_prev[x] = dst
            for x in ("event.json", "thumb.png"):
                if x in files:
                    act(shutil.copy, os.path.join(src, x), dst)
            if not DRY:
                with open(os.path.join(dst, "description.txt"), "w") as fh:
                    fh.write(e.get("description", "") + "\n\nSéquence d'origine : " + ev + "\n")
        rest = os.path.join(T, "a_supprimer", ev)
        act(os.makedirs, rest)
        for x in files:
            if x not in moved:
                act(shutil.move, os.path.join(src, x), rest)
        act(os.rmdir, src)
    else:
        dst = os.path.join(T, "a_verifier", ev)
        act(shutil.move, src, dst)
        if not DRY:
            with open(os.path.join(dst, "note.txt"), "w") as fh:
                fh.write((r.get("note") or "Rien de net repéré dans les 2 min 30 avant l'appui.") + "\n")
    done += 1
    if not DRY:
        open(f"{S}/rangement.count", "w").write(str(done))

print("\nTraités:", done, "/", len(results))
print("Problèmes:", len(problems)); print("\n".join(problems))
