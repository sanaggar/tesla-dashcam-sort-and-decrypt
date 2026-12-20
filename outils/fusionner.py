#!/usr/bin/env python3
"""Merge event folders that cover the same scene, or scenes that follow each other.
Two events are merged when they share a clip, or when their clips follow each other with less than
MAX_GAP seconds in between (several presses during one long scene, or one event right after another).
Run after ranger.py / ranger2.py / completer.py. usage: fusionner.py [--dry]
Nothing is deleted: a file already present in the merged folder is moved to Tri/a_supprimer/_doublons/."""
import os, re, sys, glob, shutil, datetime as dt

DRY = "--dry" in sys.argv
T = os.environ["TRI_DEST"]
MAX_GAP = 60  # seconds between the end of one event's footage and the start of the next
CLIP_LEN = 60

def act(fn, *a):
    print(("DRY " if DRY else "") + fn.__name__, *[os.path.relpath(x, T) if isinstance(x, str) and x.startswith(T) else x for x in a])
    if not DRY:
        fn(*a)

events = []
for d in sorted(glob.glob(f"{T}/evenements/*/")):
    d = d.rstrip("/")
    starts = sorted({dt.datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S")
                     for f in os.listdir(d) if (m := re.match(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)-\w+\.mp4$", f))})
    if starts:
        events.append({"dir": d, "t0": starts[0], "t1": starts[-1] + dt.timedelta(seconds=CLIP_LEN), "clips": set(starts)})
events.sort(key=lambda e: e["t0"])

groups, cur = [], []
for e in events:
    if cur and (e["clips"] & set().union(*(c["clips"] for c in cur))
                or (e["t0"] - max(c["t1"] for c in cur)).total_seconds() <= MAX_GAP):
        cur.append(e)
    else:
        if cur:
            groups.append(cur)
        cur = [e]
if cur:
    groups.append(cur)

merged = 0
for g in groups:
    if len(g) < 2:
        continue
    merged += 1
    dst = g[0]["dir"]
    descs = []
    for e in g:
        try:
            descs.append(f"--- {os.path.basename(e['dir'])} ---\n" + open(os.path.join(e["dir"], "description.txt")).read().strip())
        except OSError:
            pass
    print(f"\nFusion de {len(g)} événements dans {os.path.basename(dst)} "
          f"({g[0]['t0']:%H:%M:%S} → {max(e['t1'] for e in g):%H:%M:%S})")
    for e in g[1:]:
        for f in sorted(os.listdir(e["dir"])):
            src = os.path.join(e["dir"], f)
            if f == "description.txt":
                if not DRY:
                    os.remove(src)  # its text is kept in the merged description.txt
                continue
            if os.path.exists(os.path.join(dst, f)):
                dup = os.path.join(T, "a_supprimer", "_doublons", os.path.basename(e["dir"]))
                act(os.makedirs, dup, 0o777, True)
                act(shutil.move, src, dup)
            else:
                act(shutil.move, src, dst)
        act(os.rmdir, e["dir"])
    if not DRY:
        with open(os.path.join(dst, "description.txt"), "w") as fh:
            fh.write(f"{len(g)} appuis / événements qui se suivent, regroupés ici.\n\n" + "\n\n".join(descs) + "\n")
    # name the merged folder after its time span so it is easy to spot
    t1 = max(e["t1"] for e in g)
    new = os.path.join(T, "evenements", f"{g[0]['t0']:%Y-%m-%d_%Hh%M}-{t1:%Hh%M}_{len(g)}_evenements_qui_se_suivent")
    if not os.path.exists(new):
        act(os.rename, dst, new)

print(f"\nDossiers d'événements : {len(events)} → {len(events) - sum(len(g) - 1 for g in groups if len(g) > 1)} "
      f"({merged} fusions)")
