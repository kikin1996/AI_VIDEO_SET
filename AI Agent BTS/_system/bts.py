"""Engine pro behind the scenes videa 9:16.

python bts.py <plan.json> [--nahled]   (--nahled = poloviční rozlišení, rychlý render)

plan.json:
  hudba: {soubor, od (s ve skladbě = 0 ve videu), db, ducking_db, fade}
  klipy: [{zdroj, od, delka, rychlost=1, zoom=1, posun=[x,y] (-1..1), zvuk_db=-22, hlaska=false}]
         klipy jdou za sebou; delka = délka ve výsledném videu
  texty: [{typ: titul|kapitola|hlaska|konec, od, do, ...}]
  ui: {rec: true, ramecek: true}
Výstup: <složka plánu>/vystup/bts.mp4
"""
import json, os, subprocess, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_B = os.path.join(A, "fonts", "InterDisplay-Black.ttf")
FONT_R = os.path.join(A, "fonts", "Inter-Regular.ttf")
MONO = os.path.join(A, "fonts", "JetBrainsMono-Bold.ttf")
MONO_R = os.path.join(A, "fonts", "JetBrainsMono-Regular.ttf")
FPS = 30
CERVENA = (255, 59, 48)
_fc = {}


def font(p, s):
    k = (p, int(s))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, int(s))
    return _fc[k]


def ease_out(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(max(x, 0), 1)
    return x ** 3


# ---------------------------------------------------------------- střih
def barva_filtr(k):
    # Insta360 je přesycený a tvrdý: lehce ubrat sytost, zjemnit kontrast, teplejší tón.
    b = k.get("barva", {})
    sat = b.get("sytost", 0.88)
    kon = b.get("kontrast", 0.97)
    jas = b.get("jas", 0.0)
    tep = b.get("teplota", 0.03)
    f = f"eq=saturation={sat}:contrast={kon}:brightness={jas}:gamma=1.02"
    f += f",colorbalance=rm={tep}:bm={-tep}:rh={tep/2}:bh={-tep/2}"
    if b.get("log"):  # log záběr: převod přes LUT, cesta v b["log"]
        f = f"lut3d='{b['log']}'," + f
    return f


def rendruj_klip(k, i, W, H, tmp):
    out = os.path.join(tmp, f"k{i:03d}.mp4")
    rych = k.get("rychlost", 1.0)
    src_len = k["delka"] * rych
    z = k.get("zoom", 1.0)
    px, py = k.get("posun", [0, 0])
    # ořez na 9:16 + zoom (zdroj je na výšku 2160x3840 nebo 1536x2720)
    # 2,7K zdroj je 1536x2720, tedy o chlup širší než 9:16, proto min()
    cw, ch = f"min(iw\\,ih*9/16)/{z}", f"min(ih\\,iw*16/9)/{z}"
    cx = f"(iw-{cw})/2*(1+{px})"
    cy = f"(ih-{ch})/2*(1+{py})"
    vf = (f"crop={cw}:{ch}:{cx}:{cy},scale={W}:{H}:flags=lanczos,setsar=1,"
          f"setpts=(PTS-STARTPTS)/{rych},fps={FPS},{barva_filtr(k)},format=yuv420p")
    af = f"aresample=48000,asetpts=PTS-STARTPTS"
    r = rych
    while r > 2.0:
        af += ",atempo=2.0"; r /= 2
    while r < 0.5:
        af += ",atempo=0.5"; r /= 0.5
    if abs(r - 1) > 1e-3:
        af += f",atempo={r:.4f}"
    af += f",apad,atrim=0:{k['delka']:.4f}"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{k['od']:.3f}", "-t", f"{src_len + 0.2:.3f}", "-i", k["zdroj"],
           "-vf", vf, "-af", af, "-t", f"{k['delka']:.4f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
           "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out.replace(".mp4", ".mov")]
    subprocess.run(cmd, check=True)
    return out.replace(".mp4", ".mov")


# ---------------------------------------------------------------- grafika
class Grafika:
    def __init__(s, plan, W, H):
        s.p, s.W, s.H = plan, W, H
        s.k = W / 1080  # měřítko
        s.texty = plan.get("texty", [])
        s.ui = plan.get("ui", {"rec": True, "ramecek": True})
        s.delka = sum(k["delka"] for k in plan["klipy"])

    def px(s, v):
        return int(round(v * s.k))

    def stin(s, layer, r=10, a=150):
        # měkký tmavý závoj pod textem, aby byl čitelný na světlých zdech
        al = layer.split()[3].filter(ImageFilter.GaussianBlur(s.px(r)))
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        sh.putalpha(al.point(lambda v: min(255, v * a // 255)))
        return Image.alpha_composite(sh, layer)

    # -- hledáček: rohy, REC, časový kód
    def ui_vrstva(s, img, t):
        d = ImageDraw.Draw(img)
        W, H, P = s.W, s.H, s.px
        if s.ui.get("ramecek", True):
            m, L, w = P(70), P(70), max(2, P(4))
            top, bot = P(230), H - P(430)  # mimo zóny IG (popisek, tlačítka)
            c = (255, 255, 255, 200)
            for x, y, sx, sy in [(m, top, 1, 1), (W - m, top, -1, 1), (m, bot, 1, -1), (W - m, bot, -1, -1)]:
                d.line([(x, y), (x + sx * L, y)], fill=c, width=w)
                d.line([(x, y), (x, y + sy * L)], fill=c, width=w)
        if s.ui.get("rec", True):
            konec = s.ui.get("stop_od", s.delka + 1)
            f = font(MONO, P(34))
            x, y = P(112), P(262)
            if t < konec:
                if int(t * 2) % 2 == 0:
                    d.ellipse([x, y + P(6), x + P(26), y + P(32)], fill=CERVENA + (255,))
                d.text((x + P(40), y), "REC", font=f, fill=(255, 255, 255, 235))
            else:
                d.rectangle([x + P(2), y + P(8), x + P(24), y + P(30)], fill=(255, 255, 255, 235))
                d.text((x + P(40), y), "STOP", font=f, fill=(255, 255, 255, 235))
            fr = int(round(t * FPS))
            tc = f"00:{fr // (FPS * 60):02d}:{(fr // FPS) % 60:02d}:{fr % FPS:02d}"
            tw = d.textlength(tc, font=f)
            d.text((W - P(112) - tw, y), tc, font=f, fill=(255, 255, 255, 235))
            f2 = font(MONO_R, P(26))
            info = s.ui.get("info", "4K · 30P")
            d.text((P(112), H - P(492)), info, font=f2, fill=(255, 255, 255, 190))
            bat = s.ui.get("info_vpravo", "ISO AUTO")
            d.text((W - P(112) - d.textlength(bat, font=f2), H - P(492)), bat, font=f2, fill=(255, 255, 255, 190))

    # -- úvodní titulek: malý mono řádek se vypíše, velká slova vyjedou zpoza masky
    def titul(s, img, t, e):
        P = s.P = s.px
        t0, t1 = e["od"], e["do"]
        if not (t0 <= t < t1):
            return
        lt = t - t0
        out = ease_in((t - (t1 - 0.35)) / 0.35)  # odchod
        layer = Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cy = P(e.get("y", 760))
        # mono řádek (psací stroj)
        mono = e.get("maly", "BEHIND THE SCENES")
        n = int(min(len(mono), max(0, lt - 0.05) / 0.035))
        fm = font(MONO, P(36))
        txt = mono[:n] + ("_" if n < len(mono) and int(lt * 8) % 2 == 0 else "")
        mw = d.textlength(mono, font=fm)
        d.text(((s.W - mw) / 2, cy - P(120)), txt, font=fm, fill=(255, 255, 255, 255))
        # velká slova
        fb = font(FONT_B, P(e.get("vel", 150)))
        y = cy
        for j, slovo in enumerate(e["velke"]):
            st = 0.35 + j * 0.18
            p = ease_out((lt - st) / 0.55)
            if p <= 0:
                y += P(e.get("vel", 150)) * 1.02
                continue
            bb = d.textbbox((0, 0), slovo, font=fb)
            tw, th = bb[2] - bb[0], P(e.get("vel", 150))
            ww = s.W - P(140)
            sc = min(1.0, ww / tw)
            fbs = font(FONT_B, int(P(e.get("vel", 150)) * sc))
            bb = d.textbbox((0, 0), slovo, font=fbs)
            tw = bb[2] - bb[0]
            # maska: slovo vyjíždí zdola v pruhu
            word = Image.new("RGBA", (tw + P(40), int(th * 1.4)), (0, 0, 0, 0))
            wd = ImageDraw.Draw(word)
            dy = (1 - p) * th * 1.1 + out * th * 1.1
            col = tuple(e.get("barva", [255, 255, 255])) if j == len(e["velke"]) - 1 else (255, 255, 255)
            wd.text((P(20) - bb[0], -bb[1] + P(10) + dy), slovo, font=fbs, fill=col + (255,))
            layer.alpha_composite(word, (int((s.W - tw) / 2 - P(20)), int(y)))
            y += th * 1.02 * sc
        # tenká linka pod
        lp = ease_out((lt - 0.7) / 0.6) * (1 - out)
        if lp > 0:
            lw = P(360) * lp
            d.rectangle([s.W / 2 - lw / 2, y + P(26), s.W / 2 + lw / 2, y + P(30)], fill=(255, 255, 255, 230))
        pod = e.get("pod")
        if pod:
            fp = font(MONO_R, P(30))
            a = int(255 * ease_out((lt - 0.9) / 0.4) * (1 - out))
            pw = d.textlength(pod, font=fp)
            d.text(((s.W - pw) / 2, y + P(52)), pod, font=fp, fill=(255, 255, 255, a))
        if out > 0:
            al = layer.split()[3].point(lambda v: int(v * (1 - out)))
            layer.putalpha(al)
        img.alpha_composite(s.stin(layer, 14, 170))

    # -- kapitola: "02 / BYT" vlevo nahoře pod REC, vyjede a zmizí
    def kapitola(s, img, t, e):
        P = s.px
        if not (e["od"] <= t < e["do"]):
            return
        lt, zb = t - e["od"], e["do"] - t
        p = ease_out(lt / 0.35) * min(1, zb / 0.25)
        layer = Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        x0, y0 = P(112), P(330)
        f1, f2 = font(MONO, P(30)), font(FONT_B, P(64))
        cis = e.get("cislo", "")
        d.text((x0 + (1 - p) * -P(40), y0), cis, font=f1, fill=(255, 255, 255, int(220 * p)))
        nazev = e["text"]
        n = int(len(nazev) * min(1, lt / 0.3))
        d.text((x0 + (1 - p) * -P(60), y0 + P(40)), nazev[:n], font=f2, fill=(255, 255, 255, int(255 * p)))
        img.alpha_composite(s.stin(layer, 10, 150))

    # -- hláška ze štábu: bílý štítek s černým mono textem, po slovech
    def hlaska(s, img, t, e):
        P = s.px
        if not (e["od"] <= t < e["do"]):
            return
        lt, zb = t - e["od"], e["do"] - t
        layer = Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f = font(MONO, P(e.get("vel", 44)))
        slova = e["text"].split()
        casy = e.get("casy")  # časy slov od začátku hlášky
        if casy:
            n = sum(1 for c in casy if lt >= c)
        else:
            n = len(slova)
        n = max(1, n)
        # zalomení na max šířku
        maxw = s.W - P(220)
        radky, r = [], []
        for w_ in slova:
            if r and d.textlength(" ".join(r + [w_]), font=f) > maxw:
                radky.append(r); r = []
            r.append(w_)
        radky.append(r)
        p = ease_out(lt / 0.18) * min(1, zb / 0.15)
        y = P(e.get("y", 1300)) + (1 - p) * P(20)
        lh = P(e.get("vel", 44)) * 1.45
        k = 0
        for rr in radky:
            full = " ".join(rr)
            vis = " ".join(rr[:max(0, min(len(rr), n - k))])
            k += len(rr)
            tw = d.textlength(full, font=f)
            x = (s.W - tw) / 2
            if vis:
                vw = d.textlength(vis, font=f)
                d.rectangle([x - P(18), y - P(8), x + vw + P(18), y + lh - P(14)], fill=(255, 255, 255, int(245 * p)))
                d.text((x, y), vis, font=f, fill=(12, 12, 12, int(255 * p)))
            y += lh
        kdo = e.get("kdo")
        if kdo:
            fk = font(MONO_R, P(26))
            kw = d.textlength(kdo, font=fk)
            ty = P(e.get("y", 1300)) - P(48) + (1 - p) * P(20)
            d.text(((s.W - kw) / 2, ty), kdo, font=fk, fill=(255, 255, 255, int(230 * p)))
        img.alpha_composite(s.stin(layer, 12, 110))

    # -- konec: STOP, velký text na střed
    def konec(s, img, t, e):
        P = s.px
        if not (e["od"] <= t < e.get("do", 1e9)):
            return
        lt = t - e["od"]
        layer = Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        fb = font(FONT_B, P(e.get("vel", 120)))
        y = P(e.get("y", 820))
        for j, r in enumerate(e["velke"]):
            p = ease_out((lt - j * 0.15) / 0.45)
            if p <= 0:
                continue
            tw = d.textlength(r, font=fb)
            sc = min(1, (s.W - P(160)) / tw)
            fbs = font(FONT_B, int(P(e.get("vel", 120)) * sc))
            tw = d.textlength(r, font=fbs)
            col = tuple(e.get("barva", [255, 255, 255])) if j == len(e["velke"]) - 1 else (255, 255, 255)
            d.text(((s.W - tw) / 2, y + (1 - p) * P(50)), r, font=fbs, fill=col + (int(255 * p),))
            y += P(e.get("vel", 120)) * 1.05 * sc
        if e.get("maly"):
            fm = font(MONO, P(34))
            n = int(len(e["maly"]) * min(1, max(0, lt - 0.5) / 0.6))
            mw = d.textlength(e["maly"], font=fm)
            d.text(((s.W - mw) / 2, y + P(30)), e["maly"][:n], font=fm, fill=(255, 255, 255, 240))
        img.alpha_composite(s.stin(layer, 14, 170))

    def snimek(s, t):
        img = Image.new("RGBA", (s.W, s.H), (0, 0, 0, 0))
        for e in s.texty:
            if e["typ"] == "zatmavit" and e["od"] <= t < e["do"]:
                a = e.get("sila", 0.35)
                fade = min(1, (t - e["od"]) / 0.3, (e["do"] - t) / 0.3)
                img.alpha_composite(Image.new("RGBA", (s.W, s.H), (0, 0, 0, int(255 * a * fade))))
        s.ui_vrstva(img, t)
        for e in s.texty:
            fn = getattr(s, e["typ"], None)
            if fn and e["typ"] != "zatmavit":
                fn(img, t, e)
        return img


# ---------------------------------------------------------------- záblesky přechodů
def zablesky(plan):
    """Časy střihů, kde je v plánu 'blesk' = krátký bílý záblesk (přechod na beat)."""
    t, out = 0, []
    for k in plan["klipy"]:
        if k.get("blesk"):
            out.append(t)
        t += k["delka"]
    return out


def main():
    pp = sys.argv[1]
    nahled = "--nahled" in sys.argv
    plan = json.load(open(pp, encoding="utf8"))
    slozka = os.path.dirname(os.path.abspath(pp))
    W, H = (540, 960) if nahled else (1080, 1920)
    tmp = os.path.join(slozka, ".cache", "render_nahled" if nahled else "render")
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(os.path.join(slozka, "vystup"), exist_ok=True)

    # 1) klipy
    casti = []
    for i, k in enumerate(plan["klipy"]):
        print(f"klip {i + 1}/{len(plan['klipy'])}", flush=True)
        casti.append(rendruj_klip(k, i, W, H, tmp))
    lst = os.path.join(tmp, "seznam.txt")
    with open(lst, "w", encoding="utf8") as f:
        for c in casti:
            f.write(f"file '{c.replace(os.sep, '/')}'\n")
    zaklad = os.path.join(tmp, "zaklad.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", zaklad], check=True)

    # 2) zvuk: originální zvuk klipů (hlasitost podle klipu) + hudba s duckingem u hlášek
    delka = sum(k["delka"] for k in plan["klipy"])
    vol_expr, t = [], 0
    for k in plan["klipy"]:
        db = k.get("zvuk_db", -22)
        vol_expr.append(f"between(t,{t:.3f},{t + k['delka']:.3f})*{10 ** (db / 20):.4f}")
        t += k["delka"]
    orig_vol = "+".join(vol_expr)
    hb = plan["hudba"]
    duck = [(e["od"] - 0.15, e["do"] + 0.2) for e in plan.get("texty", []) if e["typ"] == "hlaska"]
    duck += [tuple(x) for x in hb.get("ducking_navic", [])]
    dk = 10 ** (hb.get("ducking_db", -9) / 20)
    if duck:
        cond = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in duck)
        hvol = f"{10 ** (hb.get('db', 0) / 20):.4f}*if(gt({cond},0),{dk:.4f},1)"
    else:
        hvol = f"{10 ** (hb.get('db', 0) / 20):.4f}"
    fade = hb.get("fade", 1.5)

    # 3) grafika: PIL snímky do ffmpeg přes rouru, vše v jednom průchodu
    G = Grafika(plan, W, H)
    flashes = zablesky(plan)
    vystup = os.path.join(slozka, "vystup", "bts_nahled.mp4" if nahled else "bts.mp4")
    flash_expr = "+".join(f"between(t,{f:.3f},{f + 0.1:.3f})*(1-(t-{f:.3f})/0.1)" for f in flashes) or "0"
    fc = (f"[0:v]eq=brightness='0.35*({flash_expr})':eval=frame[v0];"
          f"[1:v]format=rgba[g];[v0][g]overlay=0:0:format=auto,format=yuv420p[v];"
          f"[0:a]volume='{orig_vol}':eval=frame[a0];"
          f"[2:a]atrim=start={hb['od']:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
          f"volume='{hvol}':eval=frame,afade=t=in:d=0.3,afade=t=out:st={delka - fade:.3f}:d={fade}[a1];"
          f"[a0][a1]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", zaklad,
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", hb["soubor"], "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-t", f"{delka:.3f}", "-c:v", "libx264", "-preset", "medium" if not nahled else "veryfast",
           "-crf", "17" if not nahled else "24", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", vystup]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(delka * FPS))
    for i in range(n):
        if i % (FPS * 5) == 0:
            print(f"grafika {i / FPS:.0f}/{delka:.0f} s", flush=True)
        pr.stdin.write(G.snimek(i / FPS).tobytes())
    pr.stdin.close()
    pr.wait()
    if pr.returncode:
        sys.exit("ffmpeg selhal")
    print("hotovo:", vystup)


if __name__ == "__main__":
    main()
