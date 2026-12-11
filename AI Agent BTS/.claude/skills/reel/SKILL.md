---
name: reel
description: Z natočeného materiálu makléře udělá hotový realitní reel (střih, grafika z Luxe packu, zvuk, náhled a soubory do Resolve), se stránkou ke schválení textů. Použij, když uživatel napíše /reel, dá složku s raw footage nebo řekne „udělej reel/vstup“.
---
`/reel <složka> [poznámky]`. Složka je v kořeni agenta a obsahuje `raw footage/`, volitelně `fotky/` a `zadani.txt`. Bez argumentu vezmi nejnovější složku bez `vystup/`. Poznámky („dobrý je druhý pokus“, „orbit u představení bytu“, „odpočet u ceny“) mají přednost. Platí [STYL.md](../../../STYL.md) a CLAUDE.md.
`export PATH=$HOME/.pixi/bin:$PATH`, `PY=~/AI-video-tools/RobustVideoMatting/.venv/bin/python`, `A` = kořen agenta.

**Když složka už má `plan.py` a `upravy.json`** (uživatel napsal „hotovo“ nebo znovu `/reel`): přeskoč na krok 6.

1. **Přepis**: `$PY $A/_system/priprav.py "<složka>"`. Přečti i `zadani.txt`. Slova s `?`, jména a ulice ověř podle zadání.
2. **Střih**: pryč ticho a přeřeky, z opakovaných pokusů poslední dobrý. 0,12-0,15 s před prvním slovem, 0,2-0,4 s po posledním. `svih` jen při změně místa nebo tématu.
3. **Plán**: `plan.py` ve složce podle `$A/_system/vzor_plan.py` (funkce a šablony Luxe v `styl.py`). Vyber:
   - `hook()`: 1-2 slova za hlavou už na prvním snímku (Shine)
   - na větu nejvýš jedno velké slovo; žlutá = čísla a fakta, sklo = důležitá slova, bílá + `write` = adresa nebo ulice; výčty `follower`, konec věty `flicker`, ostatní `tracking`; zbytek řeči `titulky`
   - `karty` u lokality, dispozice, výnosu; mapa nebo půdorys ze složky místo ikon
   - **odpočet čísel (`pocitat`) jen u čísla, které uživatel určí. Orbit jen na vyžádání.**
   - cena, metry, výnos a adresa jen z řeči nebo `zadani.txt`
4. **Kontrola**: `python3 plan.py && $PY $A/_system/reel.py plan.json --kontrola`. Rychlá místa prohlédni a rozmazaná schovej přes `uloz(svihy=[čas])`.
5. **Stránka ke schválení** (dokud ji uživatel nevypne, stav je v CLAUDE.md): `$PY $A/_system/navrh.py "<složka>"` spusť **na pozadí**. Vyrenderuje náhledy, otevře stránku v prohlížeči a po „Uložit“ zapíše `upravy.json` a skončí, takže se o uložení dozvíš sám. Uživateli napiš 3-5 řádků: co z videa vypadlo, nejistá místa a že má stránku otevřenou. Pak čekej. Řekne-li „rovnou“, krok přeskoč.
6. **Render**: `python3 plan.py` (načte `upravy.json`) a `$PY $A/_system/reel.py plan.json` na pozadí, zhruba 7 s na 1 s videa. Prohlédni všechny `.cache/prehled_*.jpg`: překryvy, obličej, střed, diakritika. Chyby oprav a vyrenderuj znovu.
7. **Předání**: `open -R vystup/nahled.mp4` a pár řádků, co je hotové. Další připomínky zapracuj do `plan.py` nebo `upravy.json` a opakuj krok 6.

Trvalou připomínku ke stylu hned zapiš do STYL.md (u šablon a výchozích hodnot i do `styl.py`).
