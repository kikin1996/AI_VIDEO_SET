#!/usr/bin/env python3
"""Reel engine. python reel.py <plan.json> [--still t1,t2,...]
Vystup: <out>/nahled.mp4 (nahled), <out>/resolve/{zaklad_log,grafika_alpha}.mov + audio stopy.
Vse v souradnicich 1080x1920. Popis planu je ve STYL.md."""
import sys,json,os,subprocess,hashlib,math
import zlib
import numpy as np,cv2,skia,soundfile as sf
import uharfbuzz as hb
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import zvuk
HERE=os.path.dirname(os.path.abspath(__file__)); RVM=os.path.expanduser('~/AI-video-tools/RobustVideoMatting')
W,H,FPS=1080,1920,25; SS=10; SR=48000
# svisle prechody (nahore -> dole); sklo = pruhledny barevny text, pod kterym je videt zaber (AARRGGBB)
PAL={'bila':[0xFFFFFFFF]*3,'zluta':[0xFFFFA600,0xFFFFB200,0xFFFFEE00,0xFFFFC400,0xFFFF9E00],'ruzova':[0xFFFF9CF0,0xFFFB4FD6,0xFFD91FB4],
 'sklo':[0x6412A0C8,0xA070E8FA,0x5430B4D4,0xB8D2FBFF,0x640C8CB8],'sklo_teple':[0x5AF0503A,0xA0FFA870,0x54E0603C,0xB8FFDCC0,0x50D84038]}
class _Pal(dict):
    def __missing__(k,n):  # vlastni barva '#RRGGBB' nebo pruhledna 'sklo#RRGGBB'
        h=n[-6:]; c=[int(h[i:i+2],16) for i in(0,2,4)]; m=lambda f,a=255:(a<<24)|sum(int(min(255,max(0,v+(f*(255-v) if f>0 else f*v))))<<s for v,s in zip(c,(16,8,0)))
        return [m(0,0x64),m(.45,0xA0),m(0,0x54),m(.75,0xB8),m(-.25,0x64)] if n.startswith('sklo') else [m(0),m(.1),m(.38),m(.1),m(-.12)]
PAL=_Pal(PAL)
def run(c): subprocess.run(c,check=True)
def clamp(x): return max(0.,min(1.,x))
def out5(x): return 1-(1-clamp(x))**5
def in4(x): return clamp(x)**4
def smooth(x): x=clamp(x); return x*x*x*(x*(6*x-15)+10)
# ---------- vstupy
def frames(path,s,n,w,h,fmt,dt,vf=''):
    p=subprocess.Popen(['ffmpeg','-v','error','-ss',f'{s:.4f}','-i',path,'-map','0:v:0','-frames:v',str(n),'-vf',f'{vf}scale={w}:{h}:flags=lanczos','-r',str(FPS),'-f','rawvideo','-pix_fmt',fmt,'-'],stdout=subprocess.PIPE)
    sz=w*h*3*np.dtype(dt).itemsize; last=None
    for _ in range(n):
        b=p.stdout.read(sz)
        if len(b)<sz:
            if last is None: raise SystemExit('nelze cist '+path)
            yield last; continue
        last=np.frombuffer(b,dt).reshape(h,w,3); yield last
    p.stdout.close(); p.wait()
def matte(path,s,n,cache):
    """maska osoby; log se jen pro detekci zkontrastni"""
    k=hashlib.md5(f'{os.path.abspath(path)}{s}{n}{os.path.getmtime(path)}v1'.encode()).hexdigest()[:12]; f=f'{cache}/maska_{k}.npz'
    if os.path.exists(f): return np.load(f)['m']
    import torch; sys.path.insert(0,RVM); from model import MattingNetwork
    dev='mps' if torch.backends.mps.is_available() else 'cpu'
    m=MattingNetwork('resnet50').eval().to(dev); m.load_state_dict(torch.load(RVM+'/rvm_resnet50.pth',map_location=dev))
    out=np.empty((n,H,W),np.uint8); rec=[None]*4; pre=min(12,int(s*FPS))
    with torch.no_grad():
        for i,fr in enumerate(frames(path,s-pre/FPS,n+pre,W,H,'rgb24',np.uint8,'normalize=smoothing=50:independence=0,eq=saturation=1.6,')):
            x=torch.from_numpy(fr.copy()).to(dev).float().div(255).permute(2,0,1)[None]
            _,a,*rec=m(x,*rec,0.35)
            if i>=pre: out[i-pre]=(a[0,0].clamp(0,1)*255).byte().cpu().numpy()
    np.savez_compressed(f,m=out); return out
def heads(m):
    """na snimek: stred hlavy x, temeno y, sirka hlavy"""
    r=[]
    for a in m:
        rows=np.where((a>128).sum(1)>30)[0]; top=int(rows[0]) if len(rows) else 400; b=a[top+30:top+165]>128; n=b.sum(1); ok=n>20
        r.append((float(((b*np.arange(W)).sum(1)[ok]/n[ok]).mean()) if ok.any() else W/2,top,float(np.median(n[ok])) if ok.any() else 145))
    return np.array(r)
# ---------- grafika
_tf={}
def font(e):
    """Poppins primo ze souboru + HarfBuzz kvuli skutecnemu kerningu"""
    if e.get('pismo')=='serif': k='DMSerifText-'+('Italic' if e.get('kurziva') else 'Regular')  # serif z Luxe packu (Shine, Write)
    else: k='Poppins-'+({'black':'Black','extrabold':'ExtraBold','bold':'Bold','semibold':'SemiBold','medium':'Medium','regular':'Regular','light':'Light'}[e.get('vaha','bold')]+('Italic' if e.get('kurziva') else '')).replace('RegularItalic','Italic')
    if k not in _tf:
        p=os.path.expanduser(f'~/Library/Fonts/{k}.ttf'); _tf[k]=(skia.Typeface.MakeFromFile(p),hb.Font(hb.Face(hb.Blob.from_file_path(p))))
    f=skia.Font(_tf[k][0],e['vel']); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); f.setHinting(skia.FontHinting.kNone); return f,_tf[k][1]
def sazba(e):
    """pismena [(blob, x, stred)], sirka; vystredeno podle skutecne kresby, ne podle dosazeni fontu"""
    f,h=font(e); b=hb.Buffer(); b.add_str(e['text']); b.guess_segment_properties(); hb.shape(h,b,{'kern':True,'liga':False}); u=e['vel']/h.face.upem; tr=e.get('proklad',-.042 if e.get('vaha')=='regular' else -.045 if e.get('barva','').startswith('sklo') else -.03 if e.get('pismo')=='serif' else -.068)*e['vel']; x=0; q=[]
    for i,p in zip(b.glyph_infos,b.glyph_positions): q.append((i.codepoint,x+p.x_offset*u,i.cluster)); x+=p.x_advance*u+(tr if e['text'][i.cluster]!=' ' else -tr+e['vel']*.02)  # mezera mezi slovy se nestahuje
    bd=f.getBounds([g for g,_,_ in q]); ink=[(x+r.left(),x+r.right()) for (_,x,_),r in zip(q,bd) if r.width()>0]; l=min(a for a,_ in ink); r=max(b for _,b in ink); out=[]
    for (g,x,cl),rc in zip(q,bd):
        if rc.width()<=0: continue
        B=skia.TextBlobBuilder(); B.allocRunPosH(f,[g],[0.],0); out.append((B.make(),x-(l+r)/2,e['text'][:cl].count(' ')))
    return out,r-l
def icon(c,kind,s,p):
    p=skia.Paint(p); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(s*.07); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join); q=skia.Path()
    if kind=='spendlik':
        q.moveTo(0,s*.5); q.cubicTo(-s*.12,s*.25,-s*.36,s*.1,-s*.36,-s*.14); q.arcTo(skia.Rect(-s*.36,-s*.5,s*.36,s*.22),180,180,False); q.cubicTo(s*.36,s*.1,s*.12,s*.25,0,s*.5); q.addCircle(0,-s*.14,s*.12)
    elif kind=='pudorys':
        q.addRect(skia.Rect(-s*.45,-s*.42,s*.45,s*.42)); q.moveTo(0,-s*.42); q.lineTo(0,-s*.12); q.moveTo(0,s*.12); q.lineTo(0,s*.42); q.moveTo(0,s*.12); q.lineTo(s*.18,s*.12); q.moveTo(s*.36,s*.12); q.lineTo(s*.45,s*.12)
    elif kind=='graf':
        q.moveTo(-s*.45,s*.32); q.lineTo(-s*.14,s*.02); q.lineTo(s*.06,s*.18); q.lineTo(s*.45,-s*.32); q.moveTo(s*.16,-s*.32); q.lineTo(s*.45,-s*.32); q.lineTo(s*.45,-s*.03)
    c.drawPath(q,p)
def orbit(c,e,t,name,hd):
    """fotky krouzi kolem postavy; zadni polovina je za ni, predni pred ni"""
    if not e['od']<=t<e['do']: return
    n=len(e['_imgs']); R=e.get('polomer',390); w=e['vel']; h=w*e.get('pomer',.78); F=1500; cx,cy,G=hd(e,t); R*=G; w*=G; h*=G; q=[]
    for m,im in enumerate(e['_imgs']):
        a=out5((t-e['od']-m*.05)/.7); b=in4((t-(e['do']-.5)-(n-1-m)*.02)/.34); g=a*(1-b)
        if g<.02: continue
        th=2*math.pi*(m/n+e.get('otacky',.3)*(t-e['od']))-2.6*(1-a)+1.5*b; q.append((math.cos(th),th,g,im,R*(1+.25*(1-g))))
    for z,th,g,im,rr in sorted(q,key=lambda v:v[0]):
        if (z>=0)!=(name=='vpredu'): continue
        P=[]
        for u,v in((-1,-1),(1,-1),(1,1),(-1,1)):
            X=rr*math.sin(th)+u*w/2*g*math.cos(th); Z=rr*z-u*w/2*g*math.sin(th); sc=F/(F-Z); P.append(skia.Point(cx+X*sc,cy+(v*h/2*g+Z*.15)*sc))
        if abs(P[1].x()-P[0].x())<2: continue
        M=skia.Matrix(); box=[skia.Point(0,0),skia.Point(w,0),skia.Point(w,h),skia.Point(0,h)]
        if not M.setPolyToPoly(box,P): continue
        c.save(); c.concat(M); rr2=skia.RRect.MakeRectXY(skia.Rect(0,0,w,h),w*.09,w*.09)
        if z>=0: c.drawRRect(rr2.makeOffset(0,8),skia.Paint(Color=0x50000000,MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,12),AntiAlias=True))
        c.clipRRect(rr2,True); K=max(w/im.width(),h/im.height()); sw,sh=w/K,h/K
        c.drawImageRect(im,skia.Rect.MakeXYWH((im.width()-sw)/2,(im.height()-sh)/2,sw,sh),skia.Rect(0,0,w,h),skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear),skia.Paint(AntiAlias=True))
        if z<0: c.drawColor(skia.ColorSetARGB(int(70*-z),0,0,0),skia.BlendMode.kSrcATop)
        c.restore()
def draw(c,e,t,pos):
    """jeden prvek v case t; smery: zleva zprava shora zdola zoom prolnuti"""
    if not e['od']<=t<e['do']: return
    v=e.get('dovnitr','znaky'); u=e.get('ven','prolnuti'); L=('luxe','tracking','flicker')  # Luxe ma 0,7 s, na kratka slova v reelu zkraceno
    di,do=e.get('in_s',.55 if v in L else .34),e.get('out_s',.32 if u in L else .2); a=(1-2**(-11*clamp((t-e['od'])/di))) if di>.4 else out5((t-e['od'])/di); b=in4((t-(e['do']-do))/do) if e.get('ven','prolnuti') not in('strih','blik') else 0
    dx=dy=0; sc=1; D=e.get('draha',300); op=1 if v in('znaky','strih','flicker','follower','psani') else clamp(a*1.25) if v in L else min(1,(t-e['od'])/.09+.1)
    sp=1; lb=0  # Luxe: rozestup pismen a rozmazani
    if v=='luxe': dy=(1-a)*76; lb=(1-a)*.15
    if v=='tracking': sp=1+.21*(1-a); lb=(1-a)*.15
    if u=='luxe': dy+=b*76; lb+=b*.15
    if u=='tracking': sp*=1-.5*b; lb+=b*.15
    if v=='zleva': dx=-(1-a)*D
    if v=='zprava': dx=(1-a)*D
    if v=='shora': dy=-(1-a)*D*.6
    if v=='zdola': dy=(1-a)*D*.6
    if v=='zoom': sc=1+(1-a)*.16
    if v=='pop': sc=.4+.6*a
    if v=='prolnuti': op=a
    if u=='zprava': dx+=b*620
    if u=='zleva': dx-=b*620
    if u=='prolnuti': dy-=b*26
    if b>0: op*=1-b
    X,Y,G=pos(e,t); sc*=G*(1+.02*(t-e['od'])/max(.1,e['do']-e['od']))
    c.save(); c.translate(X+dx*G,Y+dy*G); c.rotate(e.get('rotace',0)); c.scale(sc,sc)
    op*=e.get('kryti',1)
    if e.get('typ')=='karta':
        s=e['vel']; r=skia.RRect.MakeRectXY(skia.Rect(-s/2,-s/2,s/2,s/2),s*.17,s*.17)
        c.drawRRect(r,skia.Paint(Color=skia.ColorSetARGB(int(80*op),0,0,0),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,18),AntiAlias=True))
        if e.get('obrazek'):
            im=e['_img']; k=max(s/im.width(),s/im.height()); w,h=s/k,s/k; c.save(); c.clipRRect(r,True); c.drawImageRect(im,skia.Rect.MakeXYWH((im.width()-w)/2,(im.height()-h)/2,w,h),skia.Rect(-s/2,-s/2,s/2,s/2),skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear),skia.Paint(Alphaf=op)); c.restore()
        else:
            c.drawRRect(r,skia.Paint(Color=skia.ColorSetARGB(int(112*op),14,18,24),AntiAlias=True))
            col=PAL[e.get('barva','bila')]; icon(c,e['ikona'],s*.52,skia.Paint(AntiAlias=True,Alphaf=op,Shader=skia.GradientShader.MakeLinear([(-s*.3,0),(s*.3,0)],col)))
        c.drawRRect(r,skia.Paint(Color=skia.ColorSetARGB(int(120*op),255,255,255),Style=skia.Paint.kStroke_Style,StrokeWidth=2.5,AntiAlias=True))
    else:
        gs,w=e['_b']
        if 'pocitat' in e:  # Luxe Count: cislo dobehne na cilovou hodnotu
            a0,a1=e['pocitat']; n=round(a0+(a1-a0)*out5((t-e['od'])/e.get('delka',.8))); tx=e['sablona'].format(f'{n:,}'.replace(',',' '))
            if tx not in e['_cnt']: e['_cnt'][tx]=sazba({**e,'text':tx})
            gs,w=e['_cnt'][tx]
        V=e['vel']; col=PAL[e.get('barva','bila')]; glass=e.get('barva','').startswith('sklo'); soft=e.get('vaha')=='regular'; q=[]
        for i,(tb,x,slovo) in enumerate(gs):
            z=0; al=op
            yy=0; bb=0; n=len(gs)
            if v=='znaky': z=out5((t-e['od']-abs(i-(n-1)/2)*e.get('krok',.02))/.4); al*=clamp(z*1.5); z=1-z
            if v=='psani' and i>=math.ceil(clamp((t-e['od'])/di)*n-1e-6): al=0  # Luxe Write: zleva doprava po znacich
            if u=='psani' and b>0 and i>=n-math.floor(b*n): al=0
            if v=='follower':  # Luxe Follower: pismena v nahodnem poradi
                kk=out5((t-e['od']-sorted(range(n),key=lambda j:zlib.crc32(f"{e['text']}{j}".encode())).index(i)*e.get('krok',.035))/.4); al*=clamp(kk*1.3); yy=(1-kk)*60; bb=(1-kk)*.15
            if al>.004: q.append((tb,x*sp,z*V*.42+yy,al,z*V*.07+(lb+bb)*V))
        def vrstva(al,blur=0,ox=0,oy=0,mode=None,color=0,sh=None):
            for tb,x,yy,a1,bl in q:
                p=skia.Paint(AntiAlias=True,Color=color or 0xFF000000); p.setAlphaf(min(1,a1*al)); r=math.hypot(blur,bl)
                if r>.4 and mode is None: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,r))
                if sh: p.setShader(sh)
                if mode is not None: p.setBlendMode(mode)
                c.drawTextBlob(tb,x+ox,yy+oy,p)
        box=skia.Rect(-w/2-V*.6,-V*1.4,w/2+V*.6,V*1.1); OUT=skia.BlendMode.kDstOut
        # plocha vypln bez lesku; prechod vodorovne s jednim horkym mistem, pomalu se hybe
        m=-w/2+(t*.22%2)*w; sh=skia.GradientShader.MakeLinear([(m,-V*.1),(m+w*1.0,V*.05)],col,None,skia.TileMode.kMirror) if len(set(col))>1 else skia.Shaders.Color(col[0])
        # stin jako v Luxe packu (ResolveFX Drop Shadow: sila .88, vzdalenost 0, mekky): tmavy zavoj kolem pisma, bez posunu
        c.saveLayer(box); st=e.get('stin',1); vrstva(min(1,(.62 if soft else .58)*st),V*(.2 if soft else .16)*max(.5,st**.5)); vrstva(min(1,.3*st),max(2,V*.04))
        if glass: vrstva(1,0,0,0,OUT)
        c.restore(); vrstva(1,sh=sh)
        if glass: d=max(1.2,V*.007); c.saveLayer(box,skia.Paint(Alphaf=.4)); vrstva(1,color=0xFFFFFFFF); vrstva(1,0,d*.4,d,OUT); c.restore()
        if e.get('zare'): c.saveLayer(box,skia.Paint(Alphaf=.42,BlendMode=skia.BlendMode.kScreen)); vrstva(1,V*.11,sh=sh); c.restore()  # Luxe glow
        k=(t-e.get('lesk',e['od']+.22))/.75  # prejizdejici lesk jako Luxe Shine, jednou po priletu slova
        if not soft and 0<k<1:
            m=-w*.8+w*1.6*smooth(k); ca,sa=math.cos(math.radians(34)),math.sin(math.radians(34)); z=V*.1; G=lambda r,a:skia.GradientShader.MakeLinear([(m-r*ca,-r*sa),(m+r*ca,r*sa)],[0x00FFFFFF,a,0x00FFFFFF],[0,.5,1])
            vrstva(1,sh=G(z*3.2,0x40FFFFFF)); vrstva(1,sh=G(z,0xE6FFFFFF))
    c.restore()
def luxe_blik(e,f):
    """Luxe Flicker: nahodne problikne behem 0,7 s prichodu nebo odchodu; True = snimek zhasnout"""
    h=lambda:(zlib.crc32(f'{e.get("text")}{f}'.encode())%1000)/1000
    k=(f/FPS-e['od'])/e.get('in_s',.55)
    if e.get('dovnitr')=='flicker' and 0<=k<1 and not (k>.77 or h()<k*1.15): return True
    k=(e['do']-f/FPS)/e.get('out_s',.4)
    return e.get('ven')=='flicker' and 0<k<1 and not (k>.77 or h()<k*1.15)
# ---------- kamera
class Kamera:
    """Drzi hlavu vodorovne presne ve stredu obrazu. Kde na to sirka zaberu nestaci, sama priblizi. Texty visi na hlave (rychlejsi tracking)."""
    def __init__(k,plan,clips,raw):
        k.plan,k.clips=plan,clips; n=len(raw); k.hl=raw.copy(); cam=raw.copy(); mn=np.ones(n); i=0; k.zac=set()
        for c in clips:
            a=slice(i,i+c['n']); k.zac.add(i)
            for j,(sh,sc) in enumerate(((2.2,5),(4,9),(14,14))): k.hl[a,j]=gaussian_filter1d(raw[a,j],sh,mode='nearest'); cam[a,j]=gaussian_filter1d(raw[a,j],sc,mode='nearest')
            x=cam[a,0]; mn[a]=gaussian_filter1d(maximum_filter1d(W/2/np.minimum(x,W-x)*1.01,41,mode='nearest'),13,mode='nearest'); i+=c['n']
        k.cam,k.mn=cam,mn
    def v(k,arr,t):
        x=min(len(arr)-1,max(0,t*FPS)); j=int(x+1e-6); f=max(0,x-j); return arr[j] if j+1>=len(arr) or j+1 in k.zac else arr[j]*(1-f)+arr[j+1]*f
    def zoom(k,t):
        ks=k.plan.get('kamera',[[0,1]]); s=ks[0][1]
        for (t0,s0,*_),(t1,s1,*r) in zip(ks,ks[1:]):
            d=r[0] if r else t1-t0
            if t>=t1-1e-6: s=s1
            elif t>=t1-d: s=s0+(s1-s0)*smooth((t-(t1-d))/d); break
        return s
    def zaklad(k,t,f=None):
        """meritko a posun bez svihu; zoom v planu je nasobek nejmensiho prirezu, ktery udrzi stred"""
        f=t if f is None else f; x,y,_=k.v(k.cam,f); s=k.zoom(t)*k.v(k.mn,f); return s,min(0,max(W-W*s,W/2-s*x)),min(0,max(H-H*s,k.plan.get('hlava_y',520)-s*y))
    def svih(k,t,text=False):
        """svih na strihu; plan.svihy = casy uvnitr zaberu (schova rozmazane misto), pri nich text stoji"""
        for c0 in [c['t0'] for c in k.clips[1:] if c.get('prechod')=='svih']+([] if text else k.plan.get('svihy',[])):
            if c0-.2<=t<c0-1e-6: q=in4((t-c0+.2)/.2); return 1+.35*q,q*760,q*420
            if c0-1e-6<=t<c0+.34: q=1-out5((t-c0)/.34); return 1+.35*q,-q*760,-q*420
        return 1,0,0
    def Ms(k,t,text=False): z,x,y=k.svih(t,text); return np.array([[z,0,W/2*(1-z)+x],[0,z,H*.4*(1-z)+y],[0,0,1]],float)
    def M(k,t,f=None):  # f = cas trackingu; behem zaverky stoji, aby tracking nerozmazal oblicej
        s,x,y=k.zaklad(t,f); return k.Ms(t)@np.array([[s,0,x],[0,s,y],[0,0,1]],float)
    def hlava(k,t):
        """na obrazovce: stred x, temeno y, sirka hlavy"""
        s,x,y=k.zaklad(t); h=k.v(k.hl,t); return s*h[0]+x,s*h[1]+y,s*h[2]
def main():
    pf=sys.argv[1]; plan=json.load(open(pf)); root=os.path.dirname(os.path.abspath(pf)); R=lambda p:p if os.path.isabs(p) else os.path.join(root,p)
    still=[float(x) for x in sys.argv[3].split(',')] if '--still' in sys.argv else None
    out=R(plan.get('vystup','vystup')); cache=root+'/.cache'; os.makedirs(out+'/resolve',exist_ok=True); os.makedirs(cache,exist_ok=True)
    clips=plan['klipy']; t=0; ms=[]
    for c in clips:
        c['n']=round((c['do']-c['od'])*FPS); c['t0']=t; t+=c['n']/FPS; c['soubor']=R(c['soubor']); ms.append(matte(c['soubor'],c['od'],c['n'],cache))
    N=sum(c['n'] for c in clips); T=N/FPS; K=Kamera(plan,clips,np.concatenate([heads(m) for m in ms]))
    els=plan['prvky']; grp={}
    for e in els:
        if e.get('ven')=='blik' or 'blikne' in e: e['do']=math.ceil(e['do']*FPS-1e-6)/FPS
    for e in els: g=grp.setdefault(e.get('skupina',id(e)),[9e9,0,0]); g[0]=min(g[0],e['od']); g[1]=max(g[1],e['do'])
    for g in grp.values(): g[2]=float(np.median([K.hlava(x)[2] for x in np.arange(g[0],min(T,g[1]),.04)]))
    def pos(e,t):
        """x stred postavy, y od temene (vzadu) nebo od brady (vpredu), meritko podle velikosti postavy; vse v px na obrazovce"""
        x,y,u=K.hlava(e['_tp'] if e.get('pevne') else t); G=min(1.35,max(.75,u/e['_u'])); front=e.get('kotva','brada' if e.get('vrstva','vpredu')=='vpredu' else 'temeno')=='brada'; px,py=e.get('posun',(0,0)); qx,qy=e.get('_pp',(0,0)); return x+e.get('x',0)*(out5((t-e['_od2'])/.4) if '_od2' in e else 1)*G+px+qx,y+(1.5*u if front else 0)+(e.get('y',0)+e.get('_s',0))*G+py+qy,G
    for e in els:
        e['_u']=grp[e.get('skupina',id(e))][2]; e['_dy']=0; e['_tp']=max(e['od'],0)+e.get('in_s',.55)  # _tp: kde stoji text, ktery nesleduje maklere
        if e.get('typ')=='orbit': e['_imgs']=[skia.Image.open(R(x)) for x in e['fotky']]; continue
        if e.get('typ')=='karta':
            if e.get('obrazek'): e['_img']=skia.Image.open(R(e['obrazek']))
            continue
        e['_cnt']={}; e['_b']=sazba({**e,'text':e['sablona'].format(f"{e['pocitat'][1]:,}".replace(',',' '))} if 'pocitat' in e else e); P=[pos(e,x) for x in np.arange(e['od'],min(T,e['do']),.04)]
        k=min((2*min(x,W-x)-110)/(e['_b'][1]*g*1.02) for x,_,g in P)  # vejit se symetricky kolem postavy, nikdy neuhybat do strany
        if k<1 and not e.get('posun'): print(f"{e['text']}: {e['vel']} -> {e['vel']*k:.0f} px"); e['vel']*=k; e['_b']=sazba(e)
        e['_dy']=max(0,max((90+e['vel']*.8*g-y)/g for _,y,g in P))
    for e in els:  # maly radek zastrceny do velkeho slova vlevo nahore
        if 'do_slova' in e:
            o=next(o for o in els if o.get('text')==e['do_slova'] and o.get('skupina')==e.get('skupina')); e['_od2']=o['od']+.03; e['_pp']=o.get('posun',(0,0));  # do te doby stoji uprostred
            e['x']=min(0,-o['_b'][1]/2+e['_b'][1]/2+e.get('odsad',.05)*o['vel']); e['y']=o['y']-o['vel']*e.get('vyska',.7)+e['vel']*e.get('zanor',.16)
    for e in els: e['_s']=max(o['_dy'] for o in els if o is e or (o.get('skupina') and o.get('skupina')==e.get('skupina') and o.get('vrstva')==e.get('vrstva')))
    if '--kontrola' in sys.argv:
        X=np.array([K.hlava(i/FPS) for i in range(N)]); print('hlava od stredu px: prumer %.0f max %.0f'%(abs(X[:,0]-W/2).mean(),abs(X[:,0]-W/2).max()),'| nejvetsi cuknuti px/snimek^2 %.1f'%abs(np.diff(X[:,0],2)).max())
        v=np.hypot(*np.gradient(K.cam[:,:2],axis=0).T); v[[i for z in K.zac for i in(z-1,z) if 0<=i<N]]=0; r=np.where(v>11)[0]
        for g in np.split(r,np.where(np.diff(r)>5)[0]+1) if len(r) else []: print(f'rychly pohyb {g[0]/FPS:.2f}-{g[-1]/FPS:.2f} s, spicka {g[v[g].argmax()]/FPS:.2f}: zkontrolovat ostrost')
        return
    if '--rozlozeni' in sys.argv:  # pro zivy nahled na strance: prvky po rozlozeni + kamera po snimcich
        ok={'_u','_s','_od2','_pp','_id','_dy','_tp'}; cam=[]
        for i in range(N):
            t=i/FPS; z,x,y=K.svih(t,True); h=K.hlava(t); cam.append([round(z,4),round(W/2*(1-z)+x,2),round(H*.4*(1-z)+y,2),*[round(float(v),2) for v in h]])
        json.dump({'els':[{k:v for k,v in e.items() if not k.startswith('_') or k in ok} for e in els],'cam':cam,'T':T},open(sys.argv[sys.argv.index('--rozlozeni')+1],'w'),ensure_ascii=False,default=lambda o:float(o) if hasattr(o,'__float__') else None)
        return
    if '--podklad' in sys.argv:  # lehke video pro zivy nahled: nahore obraz, dole maska postavy, zvuk z klipu
        o=sys.argv[sys.argv.index('--podklad')+1]; w2,h2=540,960; f=0
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w2}x{h2*2}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','22','-preset','veryfast','-g','5','-pix_fmt','yuv420p',o+'.v.mp4'],stdin=subprocess.PIPE)
        for c,m in zip(clips,ms):
            for j,fr in enumerate(frames(c['soubor'],c['od'],c['n'],W,H,'rgb24',np.uint8)):
                A=K.M(f/FPS)[:2]; im=cv2.warpAffine(fr,A,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); ma=np.clip(cv2.warpAffine(np.asarray(m[j],np.float32),A,(W,H)),0,255).astype(np.uint8)
                p.stdin.write(np.concatenate([cv2.resize(im,(w2,h2),interpolation=cv2.INTER_AREA),np.repeat(cv2.resize(ma,(w2,h2),interpolation=cv2.INTER_AREA)[...,None],3,2)]).tobytes()); f+=1
        p.stdin.close(); assert p.wait()==0; a=[]
        for c in clips: a+=['-ss',str(c['od']),'-t',str(c['n']/FPS),'-i',c['soubor']]
        run(['ffmpeg','-v','error','-y','-i',o+'.v.mp4',*a,'-filter_complex',''.join(f'[{i+1}:a:0]' for i in range(len(clips)))+f'concat=n={len(clips)}:v=0:a=1[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',o])
        os.remove(o+'.v.mp4'); return
    surf=skia.Surface(W,H)
    def blik(e,f):
        """blikani po celych snimcich: ven='blik' 2x zhasne a zmizi; 'blikne': cas = 3x zhasne a zustane"""
        r=math.ceil(e['do']*FPS-f-1e-6)
        if e.get('ven')=='blik' and r in(2,4): return True
        return 'blikne' in e and f-round(e['blikne']*FPS) in(0,2,4) or luxe_blik(e,f)
    def layer(name,f):
        act=[e for e in els if (e.get('typ')=='orbit' or e.get('vrstva','vpredu')==name) and e['od']-.04<=f/FPS+.04 and f/FPS<e['do']+.04]
        act=[e for e in act if not blik(e,f)]
        if not act: return None
        t=f/FPS; mv=any(e.get('typ')=='orbit' or t<e['od']+max(.36,e.get('in_s',.34)) and e.get('dovnitr','znaky') not in('znaky','strih') or t>e['do']-.24 for e in act) or moving(f); n=(64 if any(e.get('draha',0)>400 and t<e['od']+.16 or e.get('ven') in('zleva','zprava') and t>e['do']-.2 for e in act) else sub(f)) if mv else 1; acc=0
        for k in range(n):
            tt=t+(k/n*.8/FPS if n>1 else 0); c=surf.getCanvas(); c.clear(0); c.save(); M=K.Ms(tt,True); c.concat(skia.Matrix(M.flatten().tolist()))
            for e in act: orbit(c,e,t+(tt-t)*.4,name,pos) if e.get('typ')=='orbit' else draw(c,e,tt,pos)
            c.restore(); acc=acc+surf.toarray(colorType=skia.kRGBA_8888_ColorType,alphaType=skia.kPremul_AlphaType).astype(np.float32)if hasattr(skia,'kPremul_AlphaType') else 0
        return acc/n/255
    def sub(f): return 40 if any(-.22<f/FPS-x<.2 for x in [c['t0'] for c in clips[1:] if c.get('prechod')=='svih']+plan.get('svihy',[])) else 16
    def moving(f): return (lambda A,B:max(abs((B-A)@[x,y,1])[:2].max() for x in(0,W) for y in(0,H))>5)(K.M(f/FPS),K.M((f+.8)/FPS,f/FPS))
    def warp(img,f,k):
        S=np.diag([1/k,1/k,1.]); n=sub(f) if moving(f) else 1; acc=0
        for j in range(n):
            M=K.M((f+j/n*.8)/FPS,f/FPS)@S; acc=acc+cv2.warpAffine(img,M[:2],(W,H),flags=cv2.INTER_AREA if k==1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        return acc/n
    enc=lambda p,fmt,*a:subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt',fmt,'-s',f'{W}x{H}','-r',str(FPS),'-i','-',*a,p],stdin=subprocess.PIPE)
    tag=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709']
    if not still:
        eb=enc(out+'/resolve/zaklad_log.mov','rgb48le','-vf','scale=out_color_matrix=bt709','-c:v','prores_ks','-profile:v','3','-pix_fmt','yuv422p10le',*tag)
        eg=enc(out+'/resolve/grafika_alpha.mov','rgba64le','-vf','scale=out_color_matrix=bt709','-c:v','prores_ks','-profile:v','4444','-pix_fmt','yuva444p10le','-alpha_bits','16',*tag)
        ep=enc(cache+'/v.mp4','rgb24','-vf','scale=out_color_matrix=bt709','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p',*tag)
    f=0
    kam=sys.argv[sys.argv.index('--kam')+1] if '--kam' in sys.argv else cache  # kam ulozit snimky z --still
    for c,m in zip(clips,ms):
        j0,j1=0,c['n']; f0=f
        if still:  # dekodovat jen usek zaberu, kde jsou pozadovane snimky
            js=[round(s*FPS)-f for s in still if 0<=round(s*FPS)-f<c['n']]
            if not js: f+=c['n']; continue
            j0,j1=min(js),max(js)+1; f+=j0
        for j,fr in enumerate(frames(c['soubor'],c['od']+j0/FPS,j1-j0,W*2,H*2,'rgb48le',np.uint16),j0):
            if still and not any(abs(f/FPS-s)<.5/FPS for s in still): f+=1; continue
            base=warp(cv2.GaussianBlur(fr,(3,3),0),f,2)/65535; a=np.clip(warp(m[j],f,1)/255,0,1)[...,None]
            g=np.zeros((H,W,4),np.float32); bk=layer('vzadu',f); fg=layer('vpredu',f)
            if bk is not None:  # postava vrha na grafiku za sebou mekky stin
                st=cv2.GaussianBlur(cv2.resize(a[...,0],(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),9); st=cv2.resize(np.roll(st,4,0),(W,H))[...,None]; bk[...,:3]*=1-.3*st; g=bk*(1-a)
            if fg is not None: g=fg+g*(1-fg[...,3:])
            pv=np.clip(g[...,:3]+base*(1-g[...,3:]),0,1)
            if still: cv2.imwrite(f'{kam}/still_{f/FPS:05.2f}.jpg',(pv[...,::-1]*255).astype(np.uint8))
            else:
                st=np.concatenate([np.where(g[...,3:]>1e-4,g[...,:3]/np.maximum(g[...,3:],1e-4),0),g[...,3:]],2)
                eb.stdin.write((np.clip(base,0,1)*65535).astype(np.uint16).tobytes()); eg.stdin.write((np.clip(st,0,1)*65535).astype(np.uint16).tobytes()); ep.stdin.write((pv*255+.5).astype(np.uint8).tobytes())
            f+=1
        if still: f=f0+c['n']
    if still: return
    for p in (eb,eg,ep): p.stdin.close(); assert p.wait()==0
    # ---------- zvuk
    L=int(T*SR); voice=np.zeros(L); fx=np.zeros((L,2)); mus=np.zeros((L,2))
    for c in clips:
        x=cache+'/a.wav'; run(['ffmpeg','-v','error','-y','-ss',str(c['od']),'-t',str(c['n']/FPS),'-i',c['soubor'],'-map','0:a:0','-ac','1','-ar',str(SR),'-af','highpass=f=85,afftdn=nr=10:nf=-50,acompressor=threshold=-32dB:ratio=3:attack=8:release=120',x])
        y,_=sf.read(x); y=y[:c['n']*SR//FPS]; n=int(.012*SR); y[:n]*=np.linspace(0,1,n); y[-n:]*=np.linspace(1,0,n); i=int(c['t0']*SR)
        act=np.sqrt(np.convolve(y**2,np.ones(4800)/4800,'same')); lv=np.sqrt((y[act>np.percentile(act,50)]**2).mean()); y=np.tanh(y*(.13/lv)*1.0); voice[i:i+len(y)]+=y[:L-i]
    ev=[list(x) for x in plan.get('zvuky',[])]; videno=set()
    for e in els:
        if e.get('zvuk'): z=e['zvuk']; ev.append([z,e['od']+(.03 if z=='slovo' else .08),*([e['zvuk_db']] if 'zvuk_db' in e else [{'slovo':-21,'vzduch':-19,'nastup':-14,'duraz':-9,'dopad':-10}.get(z,-16)]),e.get('pan',0)])
        fs=([round(e['do']*FPS)-r for r in(5,3,1)] if e.get('ven')=='blik' else [])+[f for f in range(round(e['od']*FPS),round(e['do']*FPS)) if luxe_blik(e,f-1) and not luxe_blik(e,f)][:4]+([round(e['blikne']*FPS)+r for r in(1,3,5)] if 'blikne' in e else [])
        for f in fs:
            if f not in videno: videno.add(f); ev.append(['blik',f/FPS,-22,.25*(-1)**f])
    fx=zvuk.mix(ev,L)
    if plan.get('hudba'): h=plan['hudba']; y,_=sf.read(R(h['soubor']),always_2d=True); mus=zvuk.hudba(y[int(h.get('od',0)*SR):],L,h)
    v2=np.repeat(voice[:,None],2,1)
    for n,y in(('hlas',v2),('sfx',fx),('hudba',mus)): sf.write(f'{out}/resolve/{n}.wav',np.clip(y,-1,1),SR,'PCM_24')
    sf.write(cache+'/mix.wav',v2+fx+mus,SR,'FLOAT')
    run(['ffmpeg','-v','error','-y','-i',cache+'/v.mp4','-i',cache+'/mix.wav','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5:LRA=9','-ar','48000','-c:a','aac','-b:a','256k','-movflags','+faststart',out+'/nahled.mp4'])
    run(['ffmpeg','-v','error','-y','-i',out+'/nahled.mp4','-vf',"select='not(mod(n,6))',scale=210:-1,tile=10x5",'-fps_mode','vfr',cache+'/prehled_%02d.jpg'])
    print('hotovo',out,f'{T:.2f}s')
main()
