---
name: bts
description: Z natočeného materiálu (Insta360, telefon, kamera, dron) udělá hotové behind the scenes video 9:16 na Instagram, max ~40 s: výběr záběrů, střih do rytmu hudby, hlášky ze štábu s titulky, grafika „hledáček kamery“, barvy, MP4. Použij, když uživatel napíše /bts nebo chce BTS / zákulisí z natáčení nemovitosti.
---
`/bts <zdrojová složka nebo projekt> [poznámky]`. Platí CLAUDE.md a STYL_BTS.md. `A` = kořen agenta, skripty v `$A/_system/`, Python 3.12, ffmpeg v PATH.

1. **Projekt**: `projekty/<RRRR-MM-DD>_<lokalita>/` se `zadani.txt` (zdroj, lokalita, délka, poznámky). Originály se nekopírují ani nepřepisují, jen čtou.
2. **Přehled**: `python _system/nahledy.py <zdroj> <projekt>/.cache/thumbs` → kontaktní listy `list_*.jpg`, projdi všechny. Karta z kamery často obsahuje víc natáčení: když není jasné, které klipy patří k nemovitosti, zeptej se a navrhni rozsah čísel.
   Kamera Insta360 točí na výšku s rotací v metadatech (2160x3840 / 1536x2720), ffmpeg otočí sám.
3. **Detail**: `python _system/detail.py <klip> <projekt>/.cache/detail/<n>.jpg 1.5` pro vybrané klipy, vyber konkrétní časy (žádné zakryté objektivy, prsty, tmu).
4. **Hlášky**: `python _system/prepis.py <projekt>/.cache/prepis.json <klipy...>` (faster-whisper medium, CPU, pomalé, pusť na pozadí). Vyber 1 krátkou autentickou hlášku, nic soukromého (telefonáty, jména), text ověř. Časy slov do `.cache/hlaska.json`.
5. **Hudba**: z `I:/Hudba` (nebo `hudba/`). Tempo a nástup zjisti librosou (RMS po 0,1 s, beaty). Video začni v tichém úseku tak, aby nástup (drop) padl na začátek kapitoly 02. Přednost skladby „no-copyright“; licenci připomeň.
6. **Plán**: `plan.py` v projektu podle `projekty/2026-12-08_ostrava-zabreh/plan.py` → `plan.json`. Stavba: 01 cesta + příprava (tichá hudba, titulek) → 02 natáčení od dropu, střihy na beat 1–2 s, zrychlení 1,5–2,5× → hláška (hudba se ztlumí) → 03 dron/exteriér → závěr s „STOP“ a titulkem. Údaje o bytě jen ze zadání.
7. **Náhled**: `python _system/bts.py plan.json --nahled` (540x960, ~1,5 min), pak `detail.py vystup/bts_nahled.mp4 .cache/kontrola.jpg 0.5` a prohlédni: zakryté záběry, texty přes obličej, diakritika, časy hlášky.
8. **Finál**: `python _system/bts.py plan.json` (~3,5 min) → `vystup/bts.mp4` (1080x1920, H.264, -14 LUFS). Ověř délku a hlasitost (`ebur128`), otevři složku a napiš pár řádků: co je ve videu, jaká hudba, co ověřit.
Trvalé připomínky ke stylu zapisuj do STYL_BTS.md, výchozí hodnoty do `_system/bts.py`.
