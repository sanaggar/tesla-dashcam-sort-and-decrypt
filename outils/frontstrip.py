#!/usr/bin/env python3
"""Build front-camera contact sheets over a whole sequence. usage: frontstrip.py EVENT_DIR OUT_DIR [step_s]"""
import os, re, subprocess, sys, tempfile, glob, datetime as dt
from PIL import Image, ImageDraw

ev, out = sys.argv[1], sys.argv[2]
step = float(sys.argv[3]) if len(sys.argv) > 3 else 2
TW, TH, COLS, ROWS = 400, 259, 6, 5
os.makedirs(out, exist_ok=True)

frames = []  # (datetime, Image)
for f in sorted(os.listdir(ev)):
    m = re.match(r"(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)-front\.mp4$", f)
    if not m:
        continue
    t0 = dt.datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S")
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ev, f), "-vf", f"fps=1/{step},scale={TW}:{TH}",
                        "-q:v", "4", os.path.join(td, "%04d.jpg")], check=False)
        for i, p in enumerate(sorted(glob.glob(os.path.join(td, "*.jpg")))):
            frames.append((t0 + dt.timedelta(seconds=i * step), m.group(1)[11:], Image.open(p).copy()))

per = COLS * ROWS
for n in range(0, len(frames), per):
    sheet = Image.new("RGB", (COLS * TW, ROWS * (TH + 16)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, (t, clip, im) in enumerate(frames[n:n + per]):
        x, y = (i % COLS) * TW, (i // COLS) * (TH + 16)
        d.text((x + 3, y + 2), f"{t:%H:%M:%S}  clip {clip}", fill=(255, 255, 0))
        sheet.paste(im, (x, y + 16))
    sheet.save(os.path.join(out, f"front_{n // per:02d}.jpg"), quality=80)
print(out, len(frames), "images", (len(frames) + per - 1) // per, "planches")
