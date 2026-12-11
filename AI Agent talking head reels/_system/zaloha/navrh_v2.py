"""python navrh.py <slozka> [--jen-stranka] - stranka ke schvaleni textu s zivym nahledem; po 'Ulozit' zapise upravy.json a skonci"""
import sys,os,json,subprocess as sp,http.server,socket,webbrowser,html,glob,re,hashlib,shutil
P=os.path.abspath(sys.argv[1]); os.chdir(P); H=os.path.dirname(os.path.abspath(__file__)); PY=os.path.expanduser('~/AI-video-tools/RobustVideoMatting/.venv/bin/python')
plan=json.load(open('plan.json')); E=[e for e in plan['prvky'] if e.get('_id')]; T=sum(round((k['do']-k['od'])*25) for k in plan['klipy'])/25
U=json.load(open('upravy.json')) if os.path.exists('upravy.json') else {}
N='.cache/nahled'; shutil.rmtree(N,ignore_errors=True); os.makedirs(N)
def cas(e):  # snimek, kdy je text usazeny (po prichodu, pred odchodem)
    a=max(e['od'],0)+e.get('in_s',.55)+.06; b=min(e['do'],T)-e.get('out_s',.32)-.06
    return round(((a+b)/2 if b>a else (max(e['od'],0)+min(e['do'],T))/2)*25)/25
for f in glob.glob('.cache/still_*.jpg'): os.remove(f)
sp.run([PY,H+'/reel.py','plan.json','--still',','.join(sorted({f'{cas(e):.2f}' for e in E if not e.get('titulek')}))],check=True)
SAB=[('tracking','Tracking – písmena se sjedou'),('follower','Follower – náhodně po písmenech'),('flicker','Flicker – problikne'),('write','Write – vypíše se'),('shine','Shine – záře a lesk'),('slide','Slide – vyjede zdola')]
BAR=[('zluta','žlutá'),('sklo','průhledné sklo'),('bila','bílá'),('ruzova','růžová'),('sklo_teple','teplé sklo')]
PIS=[('poppins-bold','Poppins Bold'),('poppins-bold-kurziva','Poppins Bold kurzíva'),('poppins-semibold','Poppins SemiBold'),('poppins-medium','Poppins Medium'),('serif','DM Serif'),('serif-kurziva','DM Serif kurzíva')]
def sel(n,opts,v): return f'<select name="{n}">'+''.join(f'<option value="{a}"{" selected" if a==v else ""}>{b}</option>' for a,b in opts)+'</select>'
def pismo(e): return ('serif' if e.get('pismo')=='serif' else 'poppins-'+e.get('vaha','bold'))+('-kurziva' if e.get('kurziva') else '')
karty=[]; tit=[]
for e in sorted(E,key=lambda e:e['od']):
    u=U.get('prvky',{}).get(e['_id'],{}); i=html.escape(e['_id']); tx=html.escape(u.get('text',e['text']))
    if e.get('titulek') or e.get('do_slova'):
        tit.append(f'<div class="t" data-id="{i}"><span>{max(0,e["od"]):.1f} s</span><input name="text" value="{tx}"><label><input type="checkbox" name="smazat"{" checked" if u.get("smazat") else ""}> smazat</label></div>'); continue
    num=bool(re.search(r'\d',e['text'])); kr=u.get('kryti',round(e.get('kryti',1)*100))
    karty.append(f'''<div class="k" data-id="{i}" data-cas="{cas(e)}" data-od="{max(0,e['od'])}" data-do="{min(e['do'],T)}"><div class="m"><img src="/.cache/still_{cas(e):05.2f}.jpg"><div class="w">vykresluji…</div></div><div class="f">
<div class="r"><b>{max(0,e["od"]):.1f} s</b><button class="p" type="button">▶ animace</button></div>
<input name="text" value="{tx}">{sel("sablona",SAB,u.get("sablona",e.get("sablona_luxe","tracking")))}{sel("pismo",PIS,u.get("pismo",pismo(e)))}{sel("barva",BAR,u.get("barva",e.get("barva","bila")))}
{sel("misto",[("hrud","na hrudi"),("nad","za hlavou")],u.get("misto",e.get("misto","hrud"))) if e.get("misto") else ""}
<label class="s">krytí <input type="range" name="kryti" min="20" max="100" step="5" value="{kr}"><i>{kr} %</i></label>
{f'<label><input type="checkbox" name="odpocet"{" checked" if u.get("odpocet",bool(e.get("pocitat"))) else ""}> odpočet čísla</label>' if num else ""}
<label><input type="checkbox" name="smazat"{" checked" if u.get("smazat") else ""}> smazat</label></div></div>''')
ob=next((e for e in plan['prvky'] if e.get('typ')=='orbit'),None); o=U.get('orbit',{'zapnout':bool(ob),'od':ob['od'] if ob else round(T*.55,1),'do':ob['do'] if ob else round(T*.55+3,1)})
foto=len(glob.glob('fotky/*.[jJ][pP]*[gG]'))
page=f'''<!doctype html><meta charset="utf-8"><title>Návrh – {html.escape(os.path.basename(P))}</title><style>
body{{font:15px -apple-system,sans-serif;background:#111;color:#eee;margin:0;padding:24px 28px 90px}}h1{{font-size:20px;margin:0 0 4px}}p{{color:#999;margin:0 0 18px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}}.k{{background:#1c1c1e;border-radius:12px;overflow:hidden}}.m{{position:relative}}.m img,.m video{{width:100%;display:block}}
.w{{position:absolute;inset:0;display:none;align-items:center;justify-content:center;background:#000a;font-weight:600}}.k.busy .w{{display:flex}}
.f{{padding:10px;display:flex;flex-direction:column;gap:7px}}.r{{display:flex;justify-content:space-between;align-items:center}}input,select{{font:inherit;background:#2c2c2e;color:#eee;border:1px solid #3a3a3c;border-radius:7px;padding:6px 8px}}
.s{{display:flex;align-items:center;gap:8px}}.s input{{flex:1;padding:0}}.s i{{width:40px;font-style:normal;color:#999}}
label{{color:#bbb}}.t{{display:flex;gap:10px;align-items:center;margin:4px 0}}.t span{{width:48px;color:#888}}.t input[name=text]{{width:260px}}h2{{font-size:16px;margin:28px 0 8px}}
button{{font:inherit;font-weight:600;border:0;border-radius:9px;cursor:pointer}}.p{{background:#2c2c2e;color:#eee;padding:5px 10px;font-size:13px}}
.bar{{position:fixed;left:0;right:0;bottom:0;background:#000d;padding:14px 28px;display:flex;gap:16px;align-items:center}}.bar button{{background:#ffc400;padding:10px 22px}}
</style><h1>{html.escape(os.path.basename(P))} · {T:.1f} s</h1><p>Po každé změně se náhled sám překreslí (pár vteřin). ▶ ukáže animaci. Nakonec Uložit.</p>
<div class="g">{"".join(karty)}</div><h2>Malé řádky a titulky</h2>{"".join(tit)}
<h2>Orbit fotek</h2><div class="t"><label><input type="checkbox" id="oz"{" checked" if o.get("zapnout") else ""}{"" if foto>=5 else " disabled"}> zapnout</label> od <input id="oo" size=4 value="{o["od"]}"> do <input id="od" size=4 value="{o["do"]}"> s {"" if foto>=5 else f"<span style='width:auto'>(chybí fotky, je jich {foto}, potřeba aspoň 5)</span>"}</div>
<div class="bar"><button onclick="ulozit()">Uložit</button><span id="s"></span></div>
<script>
function stav(){{const pr={{}};document.querySelectorAll('[data-id]').forEach(d=>{{const u={{}};d.querySelectorAll('input,select').forEach(x=>{{if(x.name)u[x.name]=x.type=='checkbox'?x.checked:x.value}});pr[d.dataset.id]=u}});
 return {{prvky:pr,orbit:{{zapnout:oz.checked,od:oo.value,do:od.value}}}}}}
let fronta=Promise.resolve();
function nahled(k,anim){{k.classList.add('busy');fronta=fronta.then(()=>fetch('/nahled',{{method:'POST',body:JSON.stringify({{stav:stav(),id:k.dataset.id,cas:+k.dataset.cas,od:+k.dataset.od,do:+k.dataset.do,anim}})}}).then(r=>r.json()).then(j=>{{
 const m=k.querySelector('.m');m.querySelector('img,video').remove();let el;
 if(j.chyba){{alert(j.chyba)}}
 if(anim&&j.url){{el=document.createElement('video');el.autoplay=el.loop=el.muted=el.playsInline=true}}else el=document.createElement('img');
 el.src=j.url||'';m.prepend(el);k.classList.remove('busy')}}).catch(e=>{{k.classList.remove('busy');alert('Náhled se nepovedl: '+e)}}))}}
document.querySelectorAll('.k').forEach(k=>{{let tm;k.querySelectorAll('input,select').forEach(x=>x.addEventListener(x.type=='range'||x.type=='text'?'input':'change',()=>{{
 if(x.type=='range')x.nextElementSibling.textContent=x.value+' %';clearTimeout(tm);tm=setTimeout(()=>nahled(k,false),x.type=='text'?900:400)}}));k.querySelector('.p').onclick=()=>nahled(k,true)}});
document.querySelectorAll('.t input').forEach(x=>x.addEventListener('change',()=>{{}}));
function ulozit(){{fetch('/ulozit',{{method:'POST',body:JSON.stringify(stav())}}).then(r=>{{s.textContent=r.ok?'Uloženo, renderuju. Okno můžeš zavřít.':'Chyba při ukládání'}})}}
</script>'''
open('navrh.html','w').write(page)
def nahled(d):
    """vykresli jeden snimek (nebo kratkou animaci) s neulozenymi zmenami"""
    k=hashlib.md5(json.dumps(d,sort_keys=True).encode()).hexdigest()[:10]; o=f'{N}/{k}'
    if not os.path.exists(o):
        os.makedirs(o+'_tmp',exist_ok=True); json.dump(d['stav'],open(o+'_tmp/upravy.json','w'),ensure_ascii=False)
        r=sp.run(['python3','plan.py'],env={**os.environ,'UPRAVY':o+'_tmp/upravy.json','PLAN':'plan_nahled.json'},capture_output=True,text=True)
        if r.returncode: return {'chyba':'Plán se nepovedl: '+r.stderr[-300:]}
        ts=[d['cas']] if not d['anim'] else [d['od']+i/25 for i in range(int(min(d['do']-d['od'],1.6)*25))]
        r=sp.run([PY,H+'/reel.py','plan_nahled.json','--still',','.join(f'{x:.2f}' for x in ts),'--kam',o+'_tmp'],capture_output=True,text=True)
        if r.returncode: return {'chyba':'Vykreslení se nepovedlo: '+r.stderr[-300:]}
        if d['anim']: sp.run(['ffmpeg','-v','error','-y','-framerate','25','-pattern_type','glob','-i',o+'_tmp/still_*.jpg','-vf','scale=540:-2','-c:v','libx264','-pix_fmt','yuv420p','-crf','23',o+'_tmp/a.mp4'],check=True)
        os.rename(o+'_tmp',o)
    return {'url':'/'+o+('/a.mp4' if d['anim'] else f"/still_{d['cas']:05.2f}.jpg")}
class Hd(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def end_headers(self): self.send_header('Cache-Control','no-store'); super().end_headers()
    def do_GET(self):
        if self.path in('/','/index.html'): self.path='/navrh.html'
        return super().do_GET()
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path=='/nahled':
            r=json.dumps(nahled(d)).encode(); self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(r); return
        json.dump(d,open('upravy.json','w'),ensure_ascii=False,indent=1)
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok'); print('ULOZENO',P,flush=True); self.server.hotovo=True
if "--jen-stranka" in sys.argv: sys.exit()
s=socket.socket(); s.bind(('127.0.0.1',0)); port=s.getsockname()[1]; s.close()
srv=http.server.HTTPServer(('127.0.0.1',port),Hd); srv.hotovo=False; url=f'http://127.0.0.1:{port}/'; print('STRANKA',url,flush=True); webbrowser.open(url); srv.timeout=1
while not srv.hotovo: srv.handle_request()
for f in ('plan_nahled.json',): os.path.exists(f) and os.remove(f)
