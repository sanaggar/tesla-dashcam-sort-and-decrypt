#!/usr/bin/env python3
"""Complete each event folder with every clip/camera listed after revision, wherever the file sits in Tri/.
Run after ranger.py and ranger2.py. usage: completer.py [--dry]
Files found in a_supprimer are moved into the event folder; files already used by another event are copied."""
import json, glob, os, re, shutil, sys, datetime as dt

DRY = "--dry" in sys.argv
S = os.environ["TRI_TRAVAIL"]
T = os.environ["TRI_DEST"]
CAMS = {"front", "back", "left_repeater", "right_repeater", "left_pillar", "right_pillar"}

def slug(s):
    s = re.sub(r"[^a-z0-9_]+", "_", s.lower()).strip("_")
    return s[:60] or "evenement"

rev = {(e["seq"], e["name"]): e for f in glob.glob(f"{S}/results_rev/*.json") for e in json.load(open(f))}
events = []  # (seq, event dict)
for pat in ("results/lot_*.json", "results2/lot2_*.json"):
    for f in sorted(glob.glob(f"{S}/{pat}")):
        for r in json.load(open(f)):
            if r.get("found"):
                for e in r["events"]:
                    events.append((r["event"], dict(e, **{k: rev[(r["event"], e["name"])][k] for k in ("cams", "clips", "description")
                                                         if (r["event"], e["name"]) in rev and k in rev[(r["event"], e["name"])]})))

# event folders, keyed by (seq, slug)
folders = {}
for d in sorted(glob.glob(f"{T}/evenements/*/")):
    try:
        seq = re.search(r"Séquence d'origine : (\S+)", open(d + "description.txt").read()).group(1)
    except Exception:
        continue
    base = re.sub(r"_\d+$", "", os.path.basename(d.rstrip("/")))[11:]
    folders.setdefault((seq, base), []).append(d.rstrip("/"))

index = {}
for p in glob.glob(f"{T}/*/*/*.mp4"):
    index.setdefault(os.path.basename(p), []).append(p)

def find(seq, clip, cam):
    t0 = dt.datetime.strptime(seq, "%Y-%m-%d_%H-%M-%S")
    best = None
    for k in (-1, 0, 1):
        d = (t0 + dt.timedelta(days=k)).strftime("%Y-%m-%d")
        name = f"{d}_{clip}-{cam}.mp4"
        if name in index:
            gap = abs((dt.datetime.strptime(f"{d}_{clip}", "%Y-%m-%d_%H-%M-%S") - t0).total_seconds())
            if best is None or gap < best[0]:
                best = (gap, name)
    return best[1] if best else None

used = {}
moved = copied = missing = 0
problems = []
for seq, e in events:
    key = (seq, slug(e["name"]))
    lst = folders.get(key, [])
    k = used.get(key, 0); used[key] = k + 1
    if k >= len(lst):
        problems.append(f"{seq} {e['name']}: dossier d'événement introuvable"); continue
    dst = lst[k]
    for clip in e["clips"]:
        for cam in e["cams"]:
            if cam not in CAMS:
                problems.append(f"{seq}: caméra inconnue {cam}"); continue
            name = find(seq, clip, cam)
            if not name:
                missing += 1; continue  # camera/clip not recorded (short or partial clip)
            if os.path.exists(os.path.join(dst, name)):
                continue
            paths = index[name]
            src = next((p for p in paths if "/a_supprimer/" in p or "/a_verifier/" in p), None)
            if src:
                print(("DRY " if DRY else "") + "move", os.path.relpath(src, T), "->", os.path.relpath(dst, T))
                if not DRY:
                    shutil.move(src, dst)
                index[name] = [p for p in paths if p != src] + [os.path.join(dst, name)]
                moved += 1
            else:
                print(("DRY " if DRY else "") + "copy", os.path.relpath(paths[0], T), "->", os.path.relpath(dst, T))
                if not DRY:
                    shutil.copy(paths[0], dst)
                index[name].append(os.path.join(dst, name))
                copied += 1
    if not DRY and e.get("description"):
        with open(os.path.join(dst, "description.txt"), "w") as fh:
            fh.write(e["description"] + "\n\nSéquence d'origine : " + seq + "\n")

print(f"\nÉvénements: {len(events)}  déplacés: {moved}  copiés: {copied}  non enregistrés (caméra/clip absent): {missing}")
print("Problèmes:", len(problems)); print("\n".join(problems))
