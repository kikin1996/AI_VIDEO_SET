"""Animacni motor podle VBF Luxe Title Packu. Data v luxe.json; stejny vypocet je v JS strance navrh (navrh_sablona.html) -> pri zmene upravit oboje.
e['luxe'] = uplne nastaveni (zaklad + sablona + upravy uzivatele)."""
import json,math,os,zlib,copy
D=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'luxe.json'),encoding='utf-8'))
def _slouc(a,b):
    for k,v in b.items():
        if isinstance(v,dict) and isinstance(a.get(k),dict): _slouc(a[k],v)
        else: a[k]=copy.deepcopy(v)
    return a
def sablona(n,**zmeny):
    """uplne nastaveni pro sablonu n (tracking, slide, follower, write, flicker, shine, count)"""
    return _slouc(_slouc(copy.deepcopy(D['zaklad']),D['sablony'].get(n,{})),zmeny)
def _bz(p0,p1,p2,p3,x):
    lo,hi=0.,1.
    for _ in range(24):  # najit t, kde x(t)=x
        t=(lo+hi)/2; xt=(1-t)**3*p0[0]+3*(1-t)**2*t*p1[0]+3*(1-t)*t*t*p2[0]+t**3*p3[0]
        lo,hi=(t,hi) if xt<x else (lo,t)
    t=(lo+hi)/2; return (1-t)**3*p0[1]+3*(1-t)**2*t*p1[1]+3*(1-t)*t*t*p2[1]+t**3*p3[1]
def krivka(n,x):
    K=D['krivky'].get(n,D['krivky']['fast']); x=max(0.,min(1.,x))
    for a,b in zip(K,K[1:]):
        if x<=b[0]: return _bz((a[0],a[1]),(a[0]+a[4],a[1]+a[5]),(b[0]+b[2],b[1]+b[3]),(b[0],b[1]),x)
    return K[-1][1]
def prubeh(L,t,od,do):
    """p: 0 = vychozi stav, 1 = klid (muze prestrelit u back/elastic); faze 'in' nebo 'out'"""
    i,o=L['in'],L['out']
    pin=krivka(i['krivka'],(t-od-i.get('zpozdeni',0))/max(.01,i['delka'])) if i.get('on',1) else 1.
    t0=do-o.get('zpozdeni',0)-o['delka']
    pout=krivka(o['krivka'],(t-t0)/max(.01,o['delka'])) if o.get('on',1) else 0.
    return pin-pout,('out' if o.get('on',1) and t>t0 else 'in')
KLID={'proklad':1,'velikost':1,'kryti':1,'posun':0,'rotace':0,'blur':0}
def modul(L,n,p,faze):
    M=L['moduly'][n]
    if not M.get('on'): return KLID[n]
    s=M['end'] if faze=='out' and not L.get('zrcadlo',1) else M['start']; return s*(1-p)+KLID[n]*p
def posun(L,p,faze):
    d=modul(L,'posun',p,faze); M=L['moduly']['posun']; a=math.radians(M['smer_out'] if faze=='out' and not L.get('zrcadlo',1) else M['smer'])
    return d*math.cos(a),-d*math.sin(a)  # uhel jako ve Fusion: 0 = doprava, 90 = nahoru
def blik(e,f,FPS=25):
    """Flicker: v prichodu/odchodu nahodne zhasne (po celych snimcich); True = snimek zhasnout"""
    L=e['luxe']; F=L['flicker']
    if not F.get('on'): return False
    h=(zlib.crc32(f'{e.get("text")}{f}'.encode())%1000)/1000; s=max(.2,F.get('sila',1)); t=f/FPS
    k=(t-e['od']-L['in'].get('zpozdeni',0))/max(.01,L['in']['delka'])
    if L['in'].get('on',1) and 0<=k<1 and not(k>.77 or h<k*1.15/s): return True
    k=(e['do']-L['out'].get('zpozdeni',0)-t)/max(.01,L['out']['delka'])
    return bool(L['out'].get('on',1) and 0<k<1 and not(k>.77 or h<k*1.15/s))
def anim(e,t):
    """stav celeho textu: op, dx, dy (px), sc, rot (stupne), sp (nasobek rozestupu), lb (rozmazani v nasobcich velikosti pisma)"""
    L=e['luxe']; p,f=prubeh(L,t,e['od'],e['do']); fol=L['follower'].get('on')
    dx,dy=(0,0) if fol else posun(L,p,f)
    return dict(p=p,faze=f,op=1. if fol else max(0.,min(1.,modul(L,'kryti',p,f))),dx=dx,dy=dy,sc=max(.01,modul(L,'velikost',p,f)),rot=modul(L,'rotace',p,f),
                sp=modul(L,'proklad',p,f),lb=0 if fol else max(0.,modul(L,'blur',p,f))*.3)
def _poradi(rezim,n,text):
    c=(n-1)/2
    if rezim=='rl': r=[n-1-i for i in range(n)]
    elif rezim=='stred': r=[abs(i-c) for i in range(n)]          # Inside Out
    elif rezim=='kraje': r=[c-abs(i-c) for i in range(n)]        # Outside In
    elif rezim=='nahodne': o=sorted(range(n),key=lambda j:zlib.crc32(f'{text}{j}'.encode())); r=[o.index(i) for i in range(n)]  # Random One by One
    elif rezim=='chaos': r=[(zlib.crc32(f'{text}#{i}'.encode())%1000)/1000*(n-1) for i in range(n)]  # Completely Random
    else: r=list(range(n))
    return r
def glyf(e,t,i,n,A):
    """jedno pismeno: (nasobek kryti, dx, dy, rozmazani v nasobcich velikosti pisma)"""
    L=e['luxe']; al=1.; dx=dy=bl=0.
    W=L['write']
    if W.get('on'):
        p=max(0.,min(1.,A['p'])); k=math.ceil(p*n-1e-6); smer=W['smer'] if A['faze']=='in' or L.get('zrcadlo',1) else W['smer_out']
        if A['faze']=='out' and not L.get('zrcadlo',1): smer={'lr':'rl','rl':'lr'}.get(smer,smer)  # vlastni odchod: 'lr' = mizi zleva
        if (i>=k) if smer!='rl' else (i<n-k): al=0.
    F=L['follower']
    if F.get('on'):
        dl=F.get('zpozdeni',8)*.0045
        if A['faze']=='in': ti=t-_poradi(F.get('poradi','lr'),n,e['text'])[i]*dl
        else: ti=t+(n-1-_poradi(F.get('poradi_out','rl'),n,e['text'])[i])*dl
        p,f=prubeh(L,ti,e['od'],e['do']); dx,dy=posun(L,p,f); al*=max(0.,min(1.,modul(L,'kryti',p,f))); bl=max(0.,modul(L,'blur',p,f))*.3
    return al,dx,dy,bl
def lesk(e,t):
    """prejizdejici lesk: (k 0..1, uhel, sirka, mekkost) nebo None"""
    S=e['luxe']['lesk']
    if not S.get('on') or e.get('lesk')==-99: return None
    t0=e['lesk'] if isinstance(e.get('lesk'),(int,float)) else e['od']+S.get('zpozdeni',.22)
    k=(t-t0)/max(.05,S.get('delka',.75))
    return (k,S.get('uhel',-34),S.get('sirka',.1),S.get('mekkost',.32)) if 0<k<1 else None
