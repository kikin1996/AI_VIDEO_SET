"""Hustý náhled jednoho klipu: snímek každých N s, s časem. python detail.py <klip> <cil.jpg> [krok]"""
import sys, subprocess, os, tempfile
from PIL import Image, ImageDraw, ImageFont
f, out = sys.argv[1], sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
d = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
tmp = tempfile.mkdtemp()
subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf",f"fps=1/{step},scale=120:213","-q:v","4",os.path.join(tmp,"%03d.jpg")])
fr = sorted(os.listdir(tmp)); W,H,cols = 120,213,10
rows = (len(fr)+cols-1)//cols
s = Image.new("RGB",(cols*W,rows*H)); dr = ImageDraw.Draw(s); ft = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",16)
for i,n in enumerate(fr):
    x,y=(i%cols)*W,(i//cols)*H; s.paste(Image.open(os.path.join(tmp,n)),(x,y))
    dr.text((x+3,y+3),f"{i*step:.1f}",font=ft,fill="yellow",stroke_width=2,stroke_fill="black")
dr.text((3,rows*H-22),os.path.basename(f)[-7:-4]+f" {d:.0f}s",font=ft,fill="cyan",stroke_width=2,stroke_fill="black")
s.save(out,quality=80)
