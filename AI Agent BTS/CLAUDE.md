# Agent: střih behind the scenes z natáčení nemovitostí
Svislá videa 9:16 na Instagram ze zákulisí natáčení nemovitostí. Uživatel píše česky.

## Formát videa
- Sestřih z natáčení do rytmu hudby + krátké autentické hlášky ze štábu s titulky.
- Výstup: hotové MP4 k publikaci (1080x1920, H.264, -14 LUFS), žádné dolaďování v Resolve.
- Materiál je mix: telefon, kamera v logu, dron, Insta360. Log záběry převést na přirozené barvy, ostatní jen sjednotit.

## Složky
- `projekty/<natáčení>/` = jeden projekt: `raw/` (originály), volitelně `zadani.txt` (nemovitost, lidi, poznámky), `vystup/`.
- `I:/Hudba` (disk Elements) a `hudba/` = knihovna skladeb, agent vybírá podle tempa a nálady. Před publikací ověřit licenci.
- `skilly/` = převzaté skilly (rough-cut, b-roll, media-use, hyperframes…), `fonts/` = fonty.

## Postup
Vše dělá skill `/bts <zdroj> [poznámky]` (.claude/skills/bts/SKILL.md), styl v [STYL_BTS.md](STYL_BTS.md). Engine `_system/bts.py`.

## Pravidla
- Originály nikdy nepřepisovat.
- Údaje o nemovitosti (cena, metry, adresa) jen ze `zadani.txt` nebo z řeči, nikdy nevymýšlet.
