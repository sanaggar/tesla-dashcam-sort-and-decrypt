#!/usr/bin/env python3
"""Build time-sampled 6-camera mosaics for a TeslaCam event folder.
usage: mosaic.py EVENT_DIR OUT_DIR [window_s] [step_s] [full]
"""
import json, os, re, subprocess, sys, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw

CAMS = ["left_pillar", "front", "right_pillar", "left_repeater", "back", "right_repeater"]
TW, TH = 400, 259
PER_IMG = 6

ev, out = sys.argv[1], sys.argv[2]
center = sys.argv[3][1:] if len(sys.argv) > 3 and sys.argv[3].startswith("@") else None
window = 150 if (center or len(sys.argv) <= 3) else float(sys.argv[3])
step = float(sys.argv[4]) if len(sys.argv) > 4 else 5
full = len(sys.argv) > 5 and sys.argv[5] == "full"
os.makedirs(out, exist_ok=True)

clips = {}
for f in os.listdir(ev):
    m = re.match(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)-(\w+)\.mp4$", f)
    if m:
        t = dt.datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S")
        clips.setdefault(m.group(1), {"t": t})[m.group(2)] = os.path.join(ev, f)
starts = sorted(clips.values(), key=lambda c: c["t"])
try:
    evt = dt.datetime.fromisoformat(json.load(open(os.path.join(ev, "event.json")))["timestamp"])
except Exception:  # event.json missing or still encrypted: use the time in the folder name
    evt = dt.datetime.strptime(os.path.basename(os.path.normpath(ev))[:19], "%Y-%m-%d_%H-%M-%S")

def dur(p):
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip())
    except Exception:
        return 0
for c in starts:
    c["d"] = dur(c.get("front") or next(v for k, v in c.items() if k != "t"))

if center:
    hh = dt.datetime.strptime(center, "%H:%M:%S").time()
    cands = [dt.datetime.combine(starts[0]["t"].date() + dt.timedelta(days=k), hh) for k in (0, 1)]
    evt = min(cands, key=lambda c: abs((c - starts[0]["t"]).total_seconds() - 300))
    window = 15
t0 = starts[0]["t"] if full else evt - dt.timedelta(seconds=window)
t1 = starts[-1]["t"] + dt.timedelta(seconds=starts[-1]["d"]) if full else evt + dt.timedelta(seconds=15 if center else 5)
times = []
t = t0
while t <= t1:
    times.append(t); t += dt.timedelta(seconds=step)

def locate(t):
    for c in reversed(starts):
        off = (t - c["t"]).total_seconds()
        if off >= 0:
            return (c, off) if off < c["d"] else (None, None)
    return None, None

def frame(args):
    t, cam = args
    c, off = locate(t)
    if not c or cam not in c:
        return None
    try:
        data = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{off:.2f}", "-i", c[cam], "-frames:v", "1",
                                        "-vf", f"scale={TW}:{TH}", "-f", "image2pipe", "-vcodec", "ppm", "-"])
        import io
        return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return None

jobs = [(t, cam) for t in times for cam in CAMS]
with ThreadPoolExecutor(8) as ex:
    imgs = dict(zip(jobs, ex.map(frame, jobs)))

def tile(t):
    im = Image.new("RGB", (TW * 3, TH * 2 + 18), (30, 30, 30))
    d = ImageDraw.Draw(im)
    c, off = locate(t)
    rel = (t - evt).total_seconds()
    d.text((4, 2), f"{t:%H:%M:%S}  (appui {rel:+.0f}s)  clip {c['t']:%H-%M-%S}" if c else f"{t:%H:%M:%S} (no clip)", fill=(255, 255, 0))
    for i, cam in enumerate(CAMS):
        x, y = (i % 3) * TW, 18 + (i // 3) * TH
        if imgs.get((t, cam)):
            im.paste(imgs[(t, cam)], (x, y))
        d.text((x + 4, y + 4), cam, fill=(0, 255, 0))
    return im

for n in range(0, len(times), PER_IMG):
    group = times[n:n + PER_IMG]
    tiles = [tile(t) for t in group]
    W = tiles[0].width
    sheet = Image.new("RGB", (W * 2 + 6, (tiles[0].height + 6) * ((len(tiles) + 1) // 2)), (255, 255, 255))
    for i, tl in enumerate(tiles):
        sheet.paste(tl, ((i % 2) * (W + 6), (i // 2) * (tl.height + 6)))
    sheet.save(os.path.join(out, f"sheet_{n // PER_IMG:02d}.jpg"), quality=80)
print(out, len(times), "instants", (len(times) + PER_IMG - 1) // PER_IMG, "planches")
