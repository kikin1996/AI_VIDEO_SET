"""Stavebnice planu. V plan.py: from styl import *; strih(...); prvky; uloz(). Spoustet ve slozce projektu. Priklad: _system/vzor_plan.py"""
import json,glob,re,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import luxe
E=[]; K=[]; Z=[]; S=[]; FPS=25; KURZIVA=True
Y=118  # jedine misto pro Regular text: na hrudi pod bradou
_n=lambda s:re.sub(r'[^\w+%]','',s.lower()); _w=[]
def strih(kusy):
    """[(cast nazvu klipu, od, do[, 'svih'])] v poradi ve videu"""
    P=json.load(open('.cache/prepis.json')); t=0
    for c,od,do,*pr in kusy:
        m=[k for k in P if c in k]; assert len(m)==1,f'{c}: odpovida {m}'
        n=round((do-od)*FPS); K.append(dict(soubor=P[m[0]]['soubor'],od=od,do=do,**({'prechod':pr[0]} if pr else {}))); S.append(t)
        _w.extend((_n(x['w']),round(t+x['s']-od,3),round(t+x['e']-od,3)) for x in P[m[0]]['slova'] if od-.05<=x['s']<do); t+=n/FPS
    S.append(t)
def _f(text,n,po): m=[x for x in _w if x[0]==_n(text) and x[1]>=po]; assert len(m)>=n,f'slovo {text} v rezu neni'; return m[n-1]
def t(text,n=1,po=-9): return _f(text,n,po)[1]      # zacatek slova ve vyslednem videu; n = kolikaty vyskyt, po = az po case
def konec(text=None,n=1,po=-9): return _f(text,n,po)[2] if text else S[-1]
def strihy(): return S[1:-1]
# sablony z Luxe Title Packu (VBF) -> nastaveni enginu; stejne nazvy nabizi stranka ke schvaleni
SABLONY={'tracking':dict(dovnitr='tracking',ven='tracking'),'follower':dict(dovnitr='follower',ven='tracking'),'flicker':dict(dovnitr='flicker',ven='flicker'),
 'write':dict(dovnitr='psani',ven='psani',pismo='serif',in_s=.45,out_s=.25),'shine':dict(dovnitr='luxe',ven='flicker',pismo='serif',kurziva=True,zare=1),'slide':dict(dovnitr='luxe',ven='luxe'),
 'count':dict(dovnitr='luxe',ven='luxe')}
_STARE={'tracking':'tracking','follower':'follower','flicker':'flicker','psani':'write','luxe':'slide'}
def _luxe(e):
    """nastaveni animace podle Luxe packu (luxe.json) z jednodussich poli prvku"""
    n=e.get('sablona_luxe') or _STARE.get(e.get('dovnitr'))
    if not n: return
    L=luxe.sablona(n)
    if 'in_s' in e: L['in']['delka']=e['in_s']
    if 'out_s' in e: L['out']['delka']=e['out_s']
    if e.get('dovnitr')=='strih': L['in']['on']=0
    if e.get('ven') in('strih','blik'): L['out']['on']=0
    e['luxe']=L
def _sab(n,od): d=dict(SABLONY[n],sablona_luxe=n); d.update(lesk=od+.35) if n=='shine' else None; return d
def p(text,od,do,y,vel,**k): assert do>od,(text,od,do); E.append(dict(text=text,od=od,do=do,y=y,vel=vel,_id=f'{text}@{od:.2f}',**k)); _luxe(E[-1])
def nad(text,od,do,vel,vys=.06,barva='zluta',sablona='tracking',**k):
    """velke slovo za hlavou (hook, hlavni cislo)"""
    p(text,od,do,(.1-vys)*vel,vel,vrstva='vzadu',barva=barva,misto='nad',**{**_sab(sablona,od),**k})
def hook(text,do,vel,slovo_t,barva='zluta',**k):
    """hook za hlavou uz na prvnim snimku, Luxe Shine: lesk a zvuk prijdou na vyslovene slovo"""
    nad(text,-1,do,vel,vys=.1,barva=barva,sablona='shine',**{'dovnitr':'strih','lesk':slovo_t,**k}); Z.append(['duraz',slovo_t+.06,-10])
def hrud(text,od,do,vel,y=0,barva='sklo',sablona='tracking',**k): p(text,od,do,Y+60+vel*.62+y,vel,barva=barva,misto='hrud',**{**_sab(sablona,od),'zvuk':'nastup',**k})
def spolu(m,t1,v,t2,do,vel,mv=82,barva='zluta',sablona='tracking',vyska=None,zanor=None,odsad=.05,**k):
    """maly radek zastrceny vlevo nahore do velkeho slova; zlute ho prekryva, u skla je maly navrchu"""
    gl=barva.startswith('sklo'); sr=sablona=='write'; zanor=(0 if sr else .16 if gl else -.05) if zanor is None else zanor; vyska=(.8 if sr else .7) if vyska is None else vyska; g=dict(skupina=f'{v}{t2}')
    ven=_sab(sablona,t2)['ven']; a=lambda:p(m,t1,do,0,mv,vaha='regular',kurziva=KURZIVA,do_slova=v,vyska=vyska,zanor=zanor,odsad=odsad,dovnitr='luxe',in_s=.45,ven='luxe' if ven in('tracking','psani') else ven,zvuk='vzduch',**g)
    b=lambda:hrud(v,t2,do,vel,barva=barva,sablona=sablona,**{'zvuk':'nastup' if gl else 'duraz',**g,**k})
    (b(),a()) if gl or barva=='bila' else (a(),b())
def titulky(ws,do):
    """[(1-2 slova, cas)], bezna rec na hrudi, Luxe Slide"""
    for i,(w,x) in enumerate(ws): p(w,x,ws[i+1][1] if i+1<len(ws) else do,Y,80,vaha='regular',kurziva=KURZIVA,dovnitr='luxe',in_s=.3,ven='strih',skupina=f't{ws[0][1]}',zvuk='slovo',pan=.15*(-1)**i,titulek=1)
MOJE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'moje_styly.json')  # vlastni styly ze stranky; 'vychozi' plati pro nova videa
STYL_POLE=('sablona','pismo','barva','barva_hex','sklo','velikost','kryti','stin','proklad','zare','lesk','pevne')
def _linked(e): return [o for o in E if o.get('do_slova')==e['text'] and o.get('skupina')==e.get('skupina')]
def _jeden(e,u):
    """jedna uprava jednoho prvku (stejna pravidla jako patch() ve strance); False = smazan"""
    if u.get('smazat'):
        E.remove(e); [E.remove(o) for o in _linked(e)]; return False
    if u.get('text') and u['text']!=e['text']:
        for o in _linked(e): o['do_slova']=u['text']
        e['text']=u['text']
    if u.get('sablona') and u['sablona']!=e.get('sablona_luxe'):
        for k in('dovnitr','ven','pismo','kurziva','zare','lesk','in_s','out_s'): e.pop(k,None)
        if e['od']<0: e['od']=0  # hook zacina pred videem: vybrana animace se ma prehrat na zacatku
        e.update(_sab(u['sablona'],e['od'])); e.pop('lesk',None); _luxe(e)
        if u['sablona']!='shine' and e.get('vaha')!='regular': e['kurziva']=False
        if u['sablona']=='count' and 'odpocet' not in u: u={**u,'odpocet':True}
    if isinstance(u.get('luxe'),dict) and e.get('luxe'): e['luxe']=luxe._slouc(e['luxe'],u['luxe'])  # podrobne nastaveni animace ze stranky
    if u.get('misto') and u['misto']!=e.get('misto') and e.get('misto'):
        e['misto']=u['misto']; V=e['vel']
        if u['misto']=='nad': e['vrstva']='vzadu'; e['y']=.04*V
        else: e['vrstva']='vpredu'; e['y']=Y+60+V*.62
        for o in _linked(e): o['vrstva']=e['vrstva']; o['kotva']='temeno' if u['misto']=='nad' else 'brada'
    if u.get('barva')=='vlastni': e['barva']=('sklo' if u.get('sklo') else '')+u.get('barva_hex','#ffffff')
    elif u.get('barva'): e['barva']=u['barva']
    f=lambda k:u.get(k) not in (None,'')
    if f('velikost'): e['vel']*=float(u['velikost'])/100
    if f('posun_x') or f('posun_y'): e['posun']=[float(u.get('posun_x') or 0),float(u.get('posun_y') or 0)]
    if f('stin'): e['stin']=float(u['stin'])/100
    if f('proklad'): e['proklad']=float(u['proklad'])/100
    if 'zare' in u: e['zare']=1 if u['zare'] else 0
    if 'lesk' in u:
        if e.get('luxe'): e['luxe']['lesk']['on']=1 if u['lesk'] else 0
        else: e['lesk']=e['od']+.22 if u['lesk'] else -99
    if u.get('pevne') in('0','1'):  # 1 = text stoji na miste, nesleduje maklere
        e['pevne']=u['pevne']=='1'
        for o in _linked(e): o['pevne']=e['pevne']
    if u.get('vrstva') in('vpredu','vzadu'):
        e['vrstva']=u['vrstva']
        for o in _linked(e): o['vrstva']=e['vrstva']
    if f('od'):
        d=float(u['od'])-e['od']; e['od']+=d
        if isinstance(e.get('lesk'),(int,float)) and e['lesk']>-9: e['lesk']+=d
    if f('do'): e['do']=max(float(u['do']),e['od']+.2)
    if u.get('pismo'):  # 'poppins-bold', 'poppins-bold-kurziva', 'poppins-medium', 'serif', 'serif-kurziva'
        q=u['pismo'].split('-'); e['pismo']='serif' if q[0]=='serif' else 'poppins'; e['kurziva']='kurziva' in q
        if q[0]=='poppins': e['vaha']=q[1]
    if f('kryti'): e['kryti']=float(u['kryti'])/100
    m=re.search(r'\d{1,3}(?:[  ]\d{3})+|\d+',e['text'])  # i '4 500 000'
    if m and (u.get('odpocet') or (u.get('odpocet') is None and 'pocitat' in e and (f('odpocet_od') or f('odpocet_delka')))):
        e['sablona']=e['text'][:m.start()]+'{}'+e['text'][m.end():]; e['pocitat']=[int(float(u.get('odpocet_od') or (e.get('pocitat') or [0])[0])),int(re.sub(r'\D','',m.group()))]; e['delka']=float(u.get('odpocet_delka') or e.get('delka',.6))
    elif u.get('odpocet') is False: e.pop('pocitat',None)
    return True
def _uprav():
    """1) moje vychozi styly (moje_styly.json), 2) nove texty a zmeny ze stranky ke schvaleni (upravy.json)"""
    M=json.load(open(MOJE)) if os.path.exists(MOJE) else {}
    for druh,jm in (M.get('vychozi') or {}).items():
        st=(M.get('styly') or {}).get(jm)
        if not st: continue
        for e in list(E):
            if e.get('_id') and not e.get('titulek') and not e.get('typ') and ('male' if e.get('do_slova') else 'velke')==druh and e in E: _jeden(e,{k:v for k,v in st.items() if k in STYL_POLE})
    F=os.environ.get('UPRAVY','upravy.json')  # stranka pro zivy nahled podstrci docasny soubor
    U=json.load(open(F)) if os.path.exists(F) else {}
    for n in U.get('nove',[]):  # texty pridane na strance
        hrud(n.get('text','Nový text'),float(n['od']),float(n['do']),float(n.get('vel',170))); E[-1]['_id']=n['id']; E[-1]['novy']=1
    ids={e.get('_id'):e for e in E}
    for i,u in U.get('prvky',{}).items():
        e=ids.get(i)
        if not e: print('!! uprava pro neznamy prvek',i); continue
        if e in E: _jeden(e,u)
    t=U.get('titulky') or {}
    for e in E:
        if not e.get('titulek'): continue
        if t.get('barva')=='vlastni': e['barva']=t.get('barva_hex','#ffffff')
        elif t.get('barva'): e['barva']=t['barva']
        if t.get('velikost') not in(None,''): e['vel']*=float(t['velikost'])/100
        if t.get('posun_y') not in(None,''): e['posun']=[0,float(t['posun_y'])]
        if t.get('sablona'):
            for k in('dovnitr','ven','in_s','out_s'): e.pop(k,None)
            e.update({k:v for k,v in _sab(t['sablona'],e['od']).items() if k in('dovnitr','ven','in_s','out_s')}); e['sablona_luxe']=t['sablona']; e['in_s']=.3; _luxe(e)
        if t.get('pevne') in('0','1'): e['pevne']=t['pevne']=='1'
        if t.get('pismo'): q=t['pismo'].split('-'); e['pismo']='serif' if q[0]=='serif' else 'poppins'; e['kurziva']='kurziva' in q; q[0]=='poppins' and e.update(vaha=q[1])
    o=U.get('orbit')
    if o and o.get('zapnout') and not any(e.get('typ')=='orbit' for e in E):
        try: orbit(float(o['od']),float(o['do']))
        except AssertionError as x: print('!! orbit vynechan:',x)
    if o and not o.get('zapnout'): E[:]=[e for e in E if e.get('typ')!='orbit']
def karty(do,vlevo,vpravo=None):
    """(ikona spendlik/pudorys/graf nebo cesta k obrazku, cas); soumerne vedle hlavy"""
    for q,s in((vlevo,-1),(vpravo,1)):
        if q: E.append(dict(typ='karta',**{'obrazek' if '.' in q[0] else 'ikona':q[0]},od=q[1],do=do,x=s*312,y=95,vel=226,rotace=s*5,zvuk='slovo',zvuk_db=-17,vrstva='vzadu',skupina=f'k{do}',dovnitr='pop'))
def orbit(od,do):
    """JEN kdyz si ho uzivatel vyslovne vyzada"""
    f=sorted(glob.glob('fotky/*.jpg')+glob.glob('fotky/*.JPG')); f=sorted({x.lower():x for x in f}.values())[:8]; assert len(f)>=5,'na orbit je potreba aspon 5 fotek'
    E.append(dict(typ='orbit',fotky=f,od=od,do=do,vel=250,pomer=1.15,polomer=430,y=400,otacky=.2)); Z.extend(['foto',od+.12+.2*i,-20-i,.4*(-1)**(i+1)] for i in range(3))
def uloz(kamera=None,svihy=(),zvuky=(),hudba='real_estate_luxury.wav',nastup=12.21,beat=.766):
    """kamera a prubeh hudby se odvodi z prvku; kamera=[[cas,zoom,delka],...] je rucni prepis. nastup = cas, kde skladba naskoci"""
    _uprav()
    T=S[-1]; big=sorted((e for e in E if e.get('text') and e.get('vaha')!='regular'),key=lambda e:e['od']); cuts=strihy()
    if kamera is None:
        kamera=[[0,1.1],[1.2,1.0,.9]]; last=1.2; z=1.
        for i,e in enumerate(x for x in big if x['od']>1.2):
            a,b=e['od'],min(e['do'],T)
            if a<last+.05: continue
            z=1. if e.get('vrstva')=='vzadu' else min(1.34,z+.09) if z>1 and a-last<.9 else 1.12
            kamera+=[[a,kamera[-1][1]],[a+.3,z,.3],[max(b,a+.32),z+.02]]; last=max(b,a+.32)
            if z>1 and not any(0<=x['od']-last<.9 for x in big) and last+.5<T: kamera+=[[last+.5,1.02,.5]]; last+=.5
        for c in cuts:  # na strihu skok na jiny zoom
            pre=[k for k in kamera if k[0]<c-.001]; post=[k for k in kamera if k[0]>c+.4]; kamera=pre+[[c,pre[-1][1]],[c+.001,1.1 if pre[-1][1]<1.08 else 1.0,.001]]+post
    sv=[S[i] for i,k in enumerate(K) if k.get('prechod')=='svih']; D=next((c for c in sv if 3<c<nastup),None) or next((e['od'] for e in big if 3<e['od']<nastup),min(6,T/2))
    ev=[['riser',D-.02,-15],['dopad',D+.04,-10]]+[['svih',c,-9] for c in sv]+[['svih',c,-14] for c in svihy]+Z+list(zvuky); hits=[e['od'] for e in big if e.get('zvuk')=='dopad' and e['od']>D+1]
    pr=[[0,-3,.15],[max(.5,D-.62),-2,.45],[D-.5,-14,0],[D-.02,-20,0],[D+.02,1,1]]
    for h in hits:
        if h-pr[-1][0]>1: pr+=[[h-.27,1,1],[h-.2,-22,0],[h,-22,0],[h+.04,2,1]]
    pr.append([max(T,pr[-1][0]+.1),1,1])
    json.dump(dict(vystup='vystup',klipy=K,kamera=kamera,svihy=list(svihy),zvuky=ev,hudba=dict(soubor=os.path.join(os.path.dirname(os.path.abspath(__file__)),'hudba',hudba),od=round(nastup-D,3),db=-31,prubeh=pr) if hudba else None,prvky=E),open(os.environ.get('PLAN','plan.json'),'w'),ensure_ascii=False,indent=1)
    print(f'{T:.2f}s, {len(E)} prvku, hudba naskoci v {D:.2f}'); b=sorted((e['od'],e['do'],e['text']) for e in E if e.get('text') and e.get('vaha')!='regular' and e.get('vrstva')!='vzadu')
    for x,y in zip(b,b[1:]):
        if y[0]<x[1]-.02: print('!! prekryv velkych slov',x,y)
