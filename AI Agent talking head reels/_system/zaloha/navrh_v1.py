"""python navrh.py <slozka> - nahledy textu a stranka ke schvaleni; po 'Ulozit' zapise upravy.json a skonci"""
import sys,os,json,subprocess as sp,http.server,socket,webbrowser,html,glob,re
P=os.path.abspath(sys.argv[1]); os.chdir(P); H=os.path.dirname(os.path.abspath(__file__)); PY=os.path.expanduser('~/AI-video-tools/RobustVideoMatting/.venv/bin/python')
plan=json.load(open('plan.json')); E=[e for e in plan['prvky'] if e.get('_id')]; T=sum(round((k['do']-k['od'])*25) for k in plan['klipy'])/25
U=json.load(open('upravy.json')) if os.path.exists('upravy.json') else {}
def cas(e):  # snimek, kdy je text usazeny (po prichodu, pred odchodem)
    a=max(e['od'],0)+e.get('in_s',.55)+.06; b=min(e['do'],T)-e.get('out_s',.32)-.06
    return round(((a+b)/2 if b>a else (max(e['od'],0)+min(e['do'],T))/2)*25)/25
for f in glob.glob('.cache/still_*.jpg'): os.remove(f)
sp.run([PY,H+'/reel.py','plan.json','--still',','.join(sorted({f'{cas(e):.2f}' for e in E if not e.get('titulek')}))],check=True)
SAB=[('tracking','Tracking – písmena se sjedou'),('follower','Follower – náhodně po písmenech'),('flicker','Flicker – problikne'),('write','Write – vypíše se (serif)'),('shine','Shine – serif, záře, lesk'),('slide','Slide – vyjede zdola')]
BAR=[('zluta','žlutá'),('sklo','průhledné sklo'),('bila','bílá')]
def sel(n,opts,v): return f'<select name="{n}">'+''.join(f'<option value="{a}"{" selected" if a==v else ""}>{b}</option>' for a,b in opts)+'</select>'
karty=[]; tit=[]
for e in sorted(E,key=lambda e:e['od']):
    u=U.get('prvky',{}).get(e['_id'],{}); i=html.escape(e['_id']); tx=html.escape(u.get('text',e['text']))
    if e.get('titulek') or e.get('do_slova'):
        tit.append(f'<div class="t" data-id="{i}"><span>{max(0,e["od"]):.1f} s</span><input name="text" value="{tx}"><label><input type="checkbox" name="smazat"{" checked" if u.get("smazat") else ""}> smazat</label></div>'); continue
    num=bool(re.search(r'\d',e['text']))
    karty.append(f'''<div class="k" data-id="{i}"><img src=".cache/still_{cas(e):05.2f}.jpg"><div class="f"><b>{max(0,e["od"]):.1f} s</b>
<input name="text" value="{tx}">{sel("sablona",SAB,u.get("sablona",e.get("sablona_luxe","tracking")))}{sel("barva",BAR,u.get("barva",e.get("barva","bila")))}
{sel("misto",[("hrud","na hrudi"),("nad","za hlavou")],u.get("misto",e.get("misto","hrud"))) if e.get("misto") else ""}
{f'<label><input type="checkbox" name="odpocet"{" checked" if u.get("odpocet",bool(e.get("pocitat"))) else ""}> odpočet čísla</label>' if num else ""}
<label><input type="checkbox" name="smazat"{" checked" if u.get("smazat") else ""}> smazat</label></div></div>''')
ob=next((e for e in plan['prvky'] if e.get('typ')=='orbit'),None); o=U.get('orbit',{'zapnout':bool(ob),'od':ob['od'] if ob else round(T*.55,1),'do':ob['do'] if ob else round(T*.55+3,1)})
foto=len(glob.glob('fotky/*.[jJ][pP]*[gG]'))
page=f'''<!doctype html><meta charset="utf-8"><title>Návrh – {html.escape(os.path.basename(P))}</title><style>
body{{font:15px -apple-system,sans-serif;background:#111;color:#eee;margin:0;padding:24px 28px 90px}}h1{{font-size:20px;margin:0 0 4px}}p{{color:#999;margin:0 0 18px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}}.k{{background:#1c1c1e;border-radius:12px;overflow:hidden}}.k img{{width:100%;display:block}}
.f{{padding:10px;display:flex;flex-direction:column;gap:7px}}input,select{{font:inherit;background:#2c2c2e;color:#eee;border:1px solid #3a3a3c;border-radius:7px;padding:6px 8px}}
label{{color:#bbb}}.t{{display:flex;gap:10px;align-items:center;margin:4px 0}}.t span{{width:48px;color:#888}}.t input[name=text]{{width:260px}}h2{{font-size:16px;margin:28px 0 8px}}
.bar{{position:fixed;left:0;right:0;bottom:0;background:#000d;padding:14px 28px;display:flex;gap:16px;align-items:center}}button{{font:inherit;font-weight:600;background:#ffc400;border:0;border-radius:9px;padding:10px 22px;cursor:pointer}}
</style><h1>{html.escape(os.path.basename(P))} · {T:.1f} s</h1><p>Uprav texty a ulož. Pak v chatu napiš <b>hotovo</b>.</p>
<div class="g">{"".join(karty)}</div><h2>Malé řádky a titulky</h2>{"".join(tit)}
<h2>Orbit fotek</h2><div class="t"><label><input type="checkbox" id="oz"{" checked" if o.get("zapnout") else ""}{"" if foto>=5 else " disabled"}> zapnout</label> od <input id="oo" size=4 value="{o["od"]}"> do <input id="od" size=4 value="{o["do"]}"> s {"" if foto>=5 else f"<span style='width:auto'>(chybí fotky, je jich {foto}, potřeba aspoň 5)</span>"}</div>
<div class="bar"><button onclick="ulozit()">Uložit</button><span id="s"></span></div>
<script>function ulozit(){{const pr={{}};document.querySelectorAll('[data-id]').forEach(d=>{{const u={{}};d.querySelectorAll('input,select').forEach(x=>u[x.name]=x.type=='checkbox'?x.checked:x.value);pr[d.dataset.id]=u}});
fetch('/ulozit',{{method:'POST',body:JSON.stringify({{prvky:pr,orbit:{{zapnout:oz.checked,od:oo.value,do:od.value}}}})}}).then(r=>{{s.textContent=r.ok?'Uloženo. Napiš v chatu „hotovo“, okno můžeš zavřít.':'Chyba při ukládání'}})}}</script>'''
open('navrh.html','w').write(page)
class Hd(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path in('/','/index.html'): self.path='/navrh.html'
        return super().do_GET()
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length']))); json.dump(d,open('upravy.json','w'),ensure_ascii=False,indent=1)
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok'); print('ULOZENO',P,flush=True); self.server.hotovo=True
if "--jen-stranka" in sys.argv: sys.exit()
s=socket.socket(); s.bind(('127.0.0.1',0)); port=s.getsockname()[1]; s.close()
srv=http.server.HTTPServer(('127.0.0.1',port),Hd); srv.hotovo=False; url=f'http://127.0.0.1:{port}/'; print('STRANKA',url,flush=True); webbrowser.open(url); srv.timeout=1
while not srv.hotovo: srv.handle_request()
