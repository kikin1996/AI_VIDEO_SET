"""Kontaktní listy: z každého klipu 3 snímky, popsané číslem klipu. Použití: python nahledy.py <zdroj> <cil>"""
import sys, os, subprocess, json, glob
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
clips = sorted(glob.glob(os.path.join(src, "*.mp4")))
tiles = []
for f in clips:
    n = os.path.basename(f).rsplit("_", 1)[-1][:3]
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
    row = []
    for k in (1, 2, 3):
        p = os.path.join(out, f"{n}_{k}.jpg")
        if not os.path.exists(p):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(d * k / 4), "-i", f, "-frames:v", "1", "-vf", "scale=160:284", p])
        row.append(p)
    tiles.append((n, d, row))
W, H, per, cols = 160, 284, 30, 5  # 5 klipů vedle sebe, každý 3 snímky
for i in range(0, len(tiles), per):
    chunk = tiles[i:i + per]
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 3 * W + (cols - 1) * 8, rows * H), "black")
    dr = ImageDraw.Draw(sheet)
    for j, (n, d, row) in enumerate(chunk):
        x0, y0 = (j % cols) * (3 * W + 8), (j // cols) * H
        for k, p in enumerate(row):
            if os.path.exists(p):
                sheet.paste(Image.open(p), (x0 + k * W, y0))
        dr.text((x0 + 4, y0 + 4), f"{n} {d:.0f}s", font=font, fill="yellow", stroke_width=2, stroke_fill="black")
    sheet.save(os.path.join(out, f"list_{i // per:02d}.jpg"), quality=80)
print(len(tiles), "klipu")
