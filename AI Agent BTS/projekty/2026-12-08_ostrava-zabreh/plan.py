"""Plán BTS: Ostrava-Zábřeh. Spusť: python plan.py  -> plan.json"""
import json, glob, os
SRC = "I:/firemní videa kamera/insta360/08.12.26"
def z(n): return glob.glob(f"{SRC}/*_{n:03d}.mp4")[0]
B = 0.5                 # beat (117,5 BPM)
DROP = 10.5             # nástup hudby ve videu (58,47 s ve skladbě)

# (klip, od ve zdroji, délka ve videu, rychlost, extra)
strih = [
    # --- 01 cesta + příprava (tichá část hudby)
    (95, 0.5, 2.5, 1.6, {}),                 # silnice z auta, pod titulkem
    (94, 1.0, 1.5, 1.3, {}),                 # řidič
    (96, 0.3, 1.5, 2.0, {}),                 # volant, podzimní stromy
    (98, 2.5, 2.0, 2.5, {}),                 # vybalení gimbalu
    (102, 9.0, 1.5, 2.0, {}),                # kamera na gimbalu v chodbě
    (99, 2.5, 1.5, 2.5, {}),                 # stativ ve dveřích
    # --- 02 natáčení (od DROP, střihy na beat)
    (101, 4.0, 2.0, 2.2, {"blesk": True}),   # kameraman vchází do pokoje
    (104, 6.0, 1.5, 2.0, {}),                # lodžie, gimbal
    (105, 4.6, 1.5, 1.0, {}),                # voda v černém umyvadle
    (106, 9.0, 1.5, 1.3, {}),                # koupelna
    (107, 0.0, 1.5, 2.0, {}),                # kuchyň, nastavení kamery
    (108, 9.0, 1.5, 2.0, {}),                # průjezd kuchyní
    (109, 7.5, 1.5, 2.0, {}),                # průchod bytem
    (100, 0.0, 1.5, 1.5, {}),                # kameraman jde chodbou
    (103, 0.0, 1.0, 1.0, {}),                # dveře
    (110, 5.5, 2.0, 2.0, {}),                # výtah
    # --- 03 dron
    (111, 0.5, 1.5, 2.0, {"blesk": True}),
    (114, 0.0, 1.5, 2.0, {}),
    (115, 6.0, 1.5, 2.0, {}),
    (116, 0.0, 2.0, 1.5, {}),                # stín s dronem, paneláky
]
klipy = []
for n, od, d, r, x in strih:
    k = {"zdroj": z(n), "od": od, "delka": d, "rychlost": r, "zvuk_db": -24, "id": n}
    k.update(x); klipy.append(k)
t = sum(k["delka"] for k in klipy)
print("délka střihu", t)

# --- hláška ze štábu (klip 100: prohlídka s majitelkou), časy doplněny z přepisu
HL = json.load(open(".cache/hlaska.json", encoding="utf8")) if os.path.exists(".cache/hlaska.json") else {"od": 9.0, "do": 11.0, "text": "No a tam je pračka.", "casy": []}
hl_pred = HL["od"] - 0.3
hl_delka = round(HL["do"] - hl_pred + 0.4, 2)
i_vytah = next(i for i, k in enumerate(klipy) if k["id"] == 110)
klipy.insert(i_vytah, {"zdroj": z(100), "od": hl_pred, "delka": hl_delka, "rychlost": 1.0, "zvuk_db": 0, "id": "hl"})
# --- závěr: prázdný pokoj, kameraman točí (plná rychlost, klid)
klipy.append({"zdroj": z(101), "od": 9.5, "delka": 0, "rychlost": 1.0, "zvuk_db": -30, "id": 101})

CIL = 40.0
t = sum(k["delka"] for k in klipy)
klipy[-1]["delka"] = round(CIL - t, 2)
casy, t = {}, 0
for k in klipy:
    casy.setdefault(k["id"], t); k["_t"] = t; t += k["delka"]

t_hl = next(k["_t"] for k in klipy if k["id"] == "hl")
t_dron = next(k["_t"] for k in klipy if k["id"] == 111)
t_konec = klipy[-1]["_t"]
texty = [
    {"typ": "titul", "od": 0.15, "do": 4.0, "maly": "BEHIND THE SCENES", "velke": ["OSTRAVA", "ZÁBŘEH"],
     "barva": [255, 204, 0], "pod": "natáčení bytu", "y": 780, "vel": 170},
    {"typ": "kapitola", "od": 4.3, "do": 7.2, "cislo": "01", "text": "PŘÍPRAVA"},
    {"typ": "kapitola", "od": DROP, "do": DROP + 2.6, "cislo": "02", "text": "NATÁČENÍ"},
    {"typ": "hlaska", "od": t_hl + 0.3, "do": t_hl + hl_delka - 0.1, "text": HL["text"],
     "casy": HL.get("casy", []), "kdo": "z prohlídky", "y": 1280},
    {"typ": "kapitola", "od": t_dron, "do": t_dron + 2.6, "cislo": "03", "text": "DRON"},
    {"typ": "zatmavit", "od": t_konec, "do": CIL + 1, "sila": 0.3},
    {"typ": "konec", "od": t_konec + 0.2, "do": CIL + 1, "velke": ["OSTRAVA", "ZÁBŘEH"],
     "barva": [255, 204, 0], "maly": "THAT'S A WRAP", "y": 790, "vel": 150},
]
plan = {
    "hudba": {"soubor": "I:/Hudba/over-the-mountain-vlog-no-copyright-music.mp3", "od": 47.97 + 0,
              "db": 0, "ducking_db": -12, "fade": 2.0},
    "ui": {"rec": True, "ramecek": True, "stop_od": t_konec + 0.2, "info": "4K · 30P", "info_vpravo": "OSTRAVA"},
    "klipy": klipy, "texty": texty,
}
json.dump(plan, open("plan.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print("celkem", round(sum(k["delka"] for k in klipy), 2), "s, závěr", klipy[-1]["delka"], "s, hláška v", round(t_hl, 2))
