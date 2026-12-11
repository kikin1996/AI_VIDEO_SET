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
BAR=[('zluta','žlutá'),('sklo','průhledné sklo'),('bila','bílá'),('ruzova','růžová'),('sklo_teple','teplé sklo'),('vlastni','vlastní barva…')]
PIS=[(f'poppins-{v}{k}',f'Poppins {n}{" kurzíva" if k else ""}') for v,n in(('black','Black'),('extrabold','ExtraBold'),('bold','Bold'),('semibold','SemiBold'),('medium','Medium'),('regular','Regular'),('light','Light')) for k in('','-kurziva')]+[('serif','DM Serif'),('serif-kurziva','DM Serif kurzíva')]
def oz(v): return html.escape(str(v),quote=True)
def sel(n,opts,o,v=None):
    v=o if v is None else v; return f'<select name="{n}" data-o="{oz(o)}">'+''.join(f'<option value="{a}"{" selected" if a==v else ""}>{b}</option>' for a,b in opts)+'</select>'
def num(n,o,v=None,**k): v=o if v is None else v; return f'<input type="number" name="{n}" data-o="{oz(o)}" value="{oz(v)}" '+' '.join(f'{a}="{b}"' for a,b in k.items())+'>'
def rng(n,lab,o,v,a,b,st=1,jed='%'): v=o if v is None else v; return f'<label class="s">{lab}<input type="range" name="{n}" data-o="{o}" min="{a}" max="{b}" step="{st}" value="{v}"><i>{v}{jed}</i></label>'
def chk(n,lab,o,v=None): v=o if v is None else v; return f'<label><input type="checkbox" name="{n}" data-o="{int(bool(o))}"{" checked" if v else ""}> {lab}</label>'
def pismo(e): return ('serif' if e.get('pismo')=='serif' else 'poppins-'+e.get('vaha','bold'))+('-kurziva' if e.get('kurziva') else '')
def prk(e): return round(100*e.get('proklad',-.042 if e.get('vaha')=='regular' else -.045 if e.get('barva','').startswith('sklo') else -.03 if e.get('pismo')=='serif' else -.068),1)
def barva(e): b=e.get('barva','bila'); return (b,'#ffffff',False) if b in dict(BAR) else ('vlastni',b[-7:],b.startswith('sklo'))
karty=[]; tit=[]
for e in sorted(E,key=lambda e:e['od']):
    u=U.get('prvky',{}).get(e['_id'],{}); i=oz(e['_id']); g=lambda k,d=None:u.get(k,d)
    if e.get('titulek'):
        tit.append(f'<div class="t" data-id="{i}"><span>{max(0,e["od"]):.1f} s</span><input name="text" data-o="{oz(e["text"])}" value="{oz(g("text",e["text"]))}">{chk("smazat","smazat",False,g("smazat"))}</div>'); continue
    num_=bool(re.search(r'\d',e['text'])); bo,bh,bs=barva(e); mal=bool(e.get('do_slova'))
    karty.append(f"""<div class="k{' mal' if mal else ''}" data-id="{i}" data-in="{e.get('in_s',.55)}" data-out="{e.get('out_s',.32)}" data-cas="{cas(e)}"><div class="m"><img src="/.cache/still_{cas(e):05.2f}.jpg" draggable="false"><div class="w">vykresluji…</div><div class="tip">táhni = posun</div></div><div class="f">
<div class="r"><b>{max(0,e["od"]):.1f} s{' · malý řádek k „'+html.escape(e['do_slova'])+'“' if mal else ''}</b><button class="p" type="button">▶ animace</button></div>
<input name="text" data-o="{oz(e['text'])}" value="{oz(g('text',e['text']))}">
{sel("sablona",SAB,e.get("sablona_luxe","tracking"),g("sablona"))}{sel("pismo",PIS,pismo(e),g("pismo"))}
<div class="r2">{sel("barva",BAR,bo,g("barva"))}<input type="color" name="barva_hex" data-o="{bh}" value="{g('barva_hex',bh)}">{chk("sklo","průhledná",bs,g("sklo"))}</div>
{rng("velikost","velikost",100,g("velikost"),30,250,5)}{rng("kryti","krytí",round(e.get('kryti',1)*100),g("kryti"),10,100,5)}
<details><summary>víc možností</summary>
{sel("misto",[("hrud","na hrudi"),("nad","za hlavou")],e["misto"],g("misto")) if e.get("misto") else ""}
{sel("vrstva",[("vpredu","před postavou"),("vzadu","za postavou")],e.get("vrstva","vpredu"),g("vrstva"))}
<div class="r2">posun x {num("posun_x",0,g("posun_x"),step=5)} y {num("posun_y",0,g("posun_y"),step=5)}<button class="c" type="button">střed</button></div>
{rng("stin","stín",100,g("stin"),0,250,10)}{rng("proklad","proklad",prk(e),g("proklad"),-12,12,.5,'')}
<div class="r2">{chk("zare","záře",bool(e.get("zare")),g("zare"))}{chk("lesk","přejíždějící lesk",e.get("vaha")!="regular" and e.get("lesk",0)>-9,g("lesk"))}</div>
<div class="r2">od {num("od",round(e["od"],2),g("od"),step=.05)} do {num("do",round(e["do"],2),g("do"),step=.05)} s</div></details>
{chk("odpocet","odpočet čísla",bool(e.get("pocitat")),g("odpocet")) if num_ else ""}{chk("smazat","smazat",False,g("smazat"))}</div></div>""")
ob=next((e for e in plan['prvky'] if e.get('typ')=='orbit'),None); o=U.get('orbit',{'zapnout':bool(ob),'od':ob['od'] if ob else round(T*.55,1),'do':ob['do'] if ob else round(T*.55+3,1)})
foto=len(glob.glob('fotky/*.[jJ][pP]*[gG]')); ut=U.get('titulky',{})
tt=next((e for e in E if e.get('titulek')),None)
titset=f"""<div class="tset" id="tset">{sel("barva",BAR,"bila",ut.get("barva"))}<input type="color" name="barva_hex" data-o="#ffffff" value="{ut.get('barva_hex','#ffffff')}">{sel("pismo",PIS,pismo(tt) if tt else 'poppins-regular-kurziva',ut.get("pismo"))}
{rng("velikost","velikost",100,ut.get("velikost"),50,200,5)} posun y {num("posun_y",0,ut.get("posun_y"),step=10)}<button class="p" type="button" id="tn">náhled titulku</button></div><img id="ti" style="display:none">""" if tt else ''
page=f"""<!doctype html><meta charset="utf-8"><title>Návrh – {html.escape(os.path.basename(P))}</title><style>
body{{font:14px -apple-system,sans-serif;background:#111;color:#eee;margin:0;padding:24px 28px 90px}}h1{{font-size:20px;margin:0 0 4px}}p{{color:#999;margin:0 0 18px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:16px}}.k{{background:#1c1c1e;border-radius:12px;overflow:hidden}}.k.mal{{background:#18181a}}.m{{position:relative;cursor:move;user-select:none}}.m img,.m video{{width:100%;display:block}}
.w{{position:absolute;inset:0;display:none;align-items:center;justify-content:center;background:#000a;font-weight:600}}.k.busy .w{{display:flex}}.tip{{position:absolute;right:6px;top:6px;font-size:11px;background:#0008;padding:2px 6px;border-radius:5px;color:#ccc}}
.dot{{position:absolute;width:14px;height:14px;margin:-7px;border:2px solid #ffc400;border-radius:50%;pointer-events:none}}
.f{{padding:10px;display:flex;flex-direction:column;gap:7px}}.r,.r2{{display:flex;gap:8px;align-items:center;flex-wrap:wrap}}.r{{justify-content:space-between}}input,select{{font:inherit;background:#2c2c2e;color:#eee;border:1px solid #3a3a3c;border-radius:7px;padding:5px 7px}}
input[type=number]{{width:64px}}input[type=color]{{padding:0;width:34px;height:28px}}.s{{display:flex;align-items:center;gap:8px}}.s input{{flex:1;padding:0}}.s i{{width:42px;font-style:normal;color:#999}}
details{{border-top:1px solid #333;padding-top:6px}}details>*{{margin-top:7px}}summary{{cursor:pointer;color:#aaa}}
label{{color:#bbb}}.t{{display:flex;gap:10px;align-items:center;margin:4px 0}}.t span{{width:48px;color:#888}}.t input[name=text]{{width:260px}}h2{{font-size:16px;margin:28px 0 8px}}
.tset{{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px}}.tset .s{{width:220px}}#ti{{width:240px;border-radius:10px;margin:6px 0}}
button{{font:inherit;font-weight:600;border:0;border-radius:9px;cursor:pointer}}.p,.c{{background:#2c2c2e;color:#eee;padding:5px 10px;font-size:13px}}
.bar{{position:fixed;left:0;right:0;bottom:0;background:#000d;padding:14px 28px;display:flex;gap:16px;align-items:center}}.bar button{{background:#ffc400;padding:10px 22px}}
</style><h1>{html.escape(os.path.basename(P))} · {T:.1f} s</h1><p>Každá změna se sama překreslí. Text posuneš tažením myší v náhledu. ▶ přehraje animaci. Nakonec Uložit.</p>
<div class="g">{"".join(karty)}</div><h2>Titulky (běžná řeč)</h2>{titset}{"".join(tit)}
<h2>Orbit fotek</h2><div class="t"><label><input type="checkbox" id="oz"{" checked" if o.get("zapnout") else ""}{"" if foto>=5 else " disabled"}> zapnout</label> od <input id="oo" size=4 value="{o["od"]}"> do <input id="od" size=4 value="{o["do"]}"> s {"" if foto>=5 else f"<span style='width:auto'>(chybí fotky, je jich {foto}, potřeba aspoň 5)</span>"}</div>
<div class="bar"><button onclick="ulozit()">Uložit</button><span id="s"></span></div>
<script>
const val=x=>x.type=='checkbox'?x.checked:x.value, orig=x=>x.type=='checkbox'?x.dataset.o=='1':x.dataset.o;
function zmeny(d){{const u={{}};d.querySelectorAll('[name]').forEach(x=>{{if(x.closest('[data-id]')!==d&&d.id!='tset')return;if(String(val(x))!==String(orig(x)))u[x.name]=val(x)}});
 const b=d.querySelector('[name=barva]');if(b&&b.value=='vlastni'){{u.barva_hex=d.querySelector('[name=barva_hex]').value;const s=d.querySelector('[name=sklo]');if(s)u.sklo=s.checked}}return u}}
function stav(){{const pr={{}};document.querySelectorAll('[data-id]').forEach(d=>{{const u=zmeny(d);if(Object.keys(u).length)pr[d.dataset.id]=u}});const ts=document.getElementById('tset');
 return {{prvky:pr,titulky:ts?zmeny(ts):{{}},orbit:{{zapnout:oz.checked,od:oo.value,do:od.value}}}}}}
function cas(k){{const g=n=>{{const x=k.querySelector('[name='+n+']');return x?+x.value:0}};let a=Math.max(g('od'),0)+(+k.dataset.in)+.06,b=g('do')-(+k.dataset.out)-.06;return Math.round((b>a?(a+b)/2:(Math.max(g('od'),0)+g('do'))/2)*25)/25}}
let fronta=Promise.resolve();
function vykresli(k,d,hotovo){{k.classList.add('busy');fronta=fronta.then(()=>fetch('/nahled',{{method:'POST',body:JSON.stringify({{stav:stav(),...d}})}}).then(r=>r.json()).then(j=>{{k.classList.remove('busy');if(j.chyba)alert(j.chyba);else hotovo(j.url)}}).catch(e=>{{k.classList.remove('busy');alert('Náhled se nepovedl: '+e)}}))}}
function nahled(k,anim){{const od=Math.max(0,+k.querySelector('[name=od]').value),c=cas(k);vykresli(k,{{cas:c,od,do:+k.querySelector('[name=do]').value,anim}},url=>{{
 const m=k.querySelector('.m');m.querySelector('img,video').remove();let el=anim?document.createElement('video'):document.createElement('img');if(anim){{el.autoplay=el.loop=el.muted=el.playsInline=true}}el.draggable=false;el.src=url;m.prepend(el)}})}}
document.querySelectorAll('[type=range]').forEach(x=>x.addEventListener('input',()=>x.nextElementSibling.textContent=x.value+(x.name=='proklad'?'':' %')));
document.querySelectorAll('.k').forEach(k=>{{let tm;const zmena=(ms)=>{{clearTimeout(tm);tm=setTimeout(()=>nahled(k,false),ms)}};
 k.querySelectorAll('input,select').forEach(x=>x.addEventListener(x.type=='range'||x.type=='text'||x.type=='number'||x.type=='color'?'input':'change',()=>zmena(x.type=='text'?900:500)));
 k.querySelector('.p').onclick=()=>nahled(k,true);
 k.querySelector('.c').onclick=()=>{{k.querySelector('[name=posun_x]').value=0;k.querySelector('[name=posun_y]').value=0;zmena(10)}};
 const m=k.querySelector('.m');let st=null,dot;
 m.addEventListener('pointerdown',ev=>{{const r=m.getBoundingClientRect();st=[ev.clientX,ev.clientY,r];dot=document.createElement('div');dot.className='dot';m.appendChild(dot);m.setPointerCapture(ev.pointerId)}});
 m.addEventListener('pointermove',ev=>{{if(!st)return;dot.style.left=(ev.clientX-st[2].left)+'px';dot.style.top=(ev.clientY-st[2].top)+'px'}});
 m.addEventListener('pointerup',ev=>{{if(!st)return;const s=1080/st[2].width,dx=Math.round((ev.clientX-st[0])*s/5)*5,dy=Math.round((ev.clientY-st[1])*s/5)*5;dot.remove();st=null;if(!dx&&!dy)return;
  const X=k.querySelector('[name=posun_x]'),Y=k.querySelector('[name=posun_y]');X.value=+X.value+dx;Y.value=+Y.value+dy;zmena(10)}});
}});
const tn=document.getElementById('tn');if(tn){{const ts=document.getElementById('tset');let tm;const f=()=>{{const t=document.querySelector('.t[data-id]');const id=t.dataset.id,c=Math.round((parseFloat(id.split('@')[1])+.45)*25)/25;
 vykresli(ts,{{cas:c,od:c,do:c+1,anim:false}},url=>{{ti.src=url;ti.style.display='block'}})}};tn.onclick=f;ts.querySelectorAll('input,select').forEach(x=>x.addEventListener(x.type=='range'||x.type=='number'||x.type=='color'?'input':'change',()=>{{clearTimeout(tm);tm=setTimeout(f,500)}}))}}
function ulozit(){{fetch('/ulozit',{{method:'POST',body:JSON.stringify(stav())}}).then(r=>{{s.textContent=r.ok?'Uloženo, renderuju. Okno můžeš zavřít.':'Chyba při ukládání'}})}}
</script>"""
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
