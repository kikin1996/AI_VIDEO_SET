#!/usr/bin/env python3
"""Reel engine. python reel.py <plan.json> [--still t1,t2,...]
Vystup: <out>/nahled.mp4 (nahled), <out>/resolve/{zaklad_log,grafika_alpha}.mov + audio stopy.
Vse v souradnicich 1080x1920. Popis planu je ve STYL.md."""
import sys,json,os,subprocess,hashlib,math
import numpy as np,cv2,skia,soundfile as sf
from scipy.signal import resample_poly
HERE=os.path.dirname(os.path.abspath(__file__)); RVM=os.path.expanduser('~/AI-video-tools/RobustVideoMatting')
W,H,FPS=1080,1920,25; SS=10; SR=48000
PAL={'bila':[0xFFFFFFFF]*3,'zluta':[0xFFFF9D00,0xFFFFF200,0xFFFFA200],'ruzova':[0xFFFF1FD0,0xFFFF8CF5,0xFFF000C0],
 # sklo = pruhledny barevny text, pod kterym je videt zaber (AARRGGBB)
 'sklo':[0xB81C5F80,0xE87FE3F2,0x9A3F86A8,0xF0C4F6FF,0xA81A4A6B],'sklo_teple':[0xC0E8483A,0xE8FFA06B,0x98803070,0xF0FF8A4C,0xB0B03050]}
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
    r=[]
    for a in m:
        rows=np.where((a>128).sum(1)>30)[0]; top=int(rows[0]) if len(rows) else 400
        xs=np.where((a[top:top+170]>128).any(0))[0]; r.append((float(xs.mean()) if len(xs) else W/2,top))
    return np.array(r)
# ---------- grafika
_tf={}
def font(e):
    k=(e.get('vaha','bold'),bool(e.get('kurziva')))
    if k not in _tf:
        w={'bold':700,'medium':500,'regular':400,'light':300}[k[0]]
        _tf[k]=skia.Typeface('Poppins',skia.FontStyle(w,5,skia.FontStyle.kItalic_Slant if k[1] else skia.FontStyle.kUpright_Slant))
    f=skia.Font(_tf[k],e['vel']); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
def blob(e):
    f=font(e); g=f.textToGlyphs(e['text']); tr=e.get('proklad',-.04)*e['vel']; x=0; xs=[]
    for i,w in enumerate(f.getWidths(g)):
        xs.append(x); x+=w+tr
        if e['text'][i:i+2].lower() in ('rn','rň','rm','ri','rí'): x+=e['vel']*.045  # jinak se 'rn' cte jako 'm'
    b=skia.TextBlobBuilder(); b.allocRunPosH(f,g,xs,0); return b.make(),x-tr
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
    n=len(e['_imgs']); R=e.get('polomer',390); w=e['vel']; h=w*e.get('pomer',.78); F=1500; i=min(len(hd)-1.001,t*FPS); j=int(i); k=i-j; hx,hy=hd[j]*(1-k)+hd[j+1]*k; cx,cy=hx+e.get('x',0),hy+e.get('y',480); q=[]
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
def draw(c,e,t):
    """jeden prvek v case t; smery: zleva zprava shora zdola zoom prolnuti"""
    if not e['od']<=t<e['do']: return
    di,do=e.get('in_s',.34),e.get('out_s',.2); a=out5((t-e['od'])/di); b=in4((t-(e['do']-do))/do) if e.get('ven','zprava') not in('strih','blik') else 0
    dx=dy=0; sc=1; op=min(1,(t-e['od'])/.1+.15); D=e.get('draha',620); v=e.get('dovnitr','zleva')
    if v=='zleva': dx=-(1-a)*D
    if v=='zprava': dx=(1-a)*D
    if v=='shora': dy=-(1-a)*D*.7
    if v=='zdola': dy=(1-a)*D*.7
    if v=='zoom': sc=1+(1-a)*.9
    if v=='pop': sc=.4+.6*a
    if v=='prolnuti': op=a
    u=e.get('ven','zprava')
    if u=='zprava': dx+=b*900
    if u=='zleva': dx-=b*900
    if u=='prolnuti': op*=1-b
    if b>0: op*=1-b*.7
    life=(t-e['od'])/max(.1,e['do']-e['od']); sc*=1+.025*life
    c.save(); c.translate(e['_x']+dx,e['_y']+dy); c.rotate(e.get('rotace',0)); c.scale(sc,sc)
    op*=e.get('kryti',1)
    if e.get('typ')=='karta':
        s=e['vel']; r=skia.RRect.MakeRectXY(skia.Rect(-s/2,-s/2,s/2,s/2),s*.17,s*.17)
        c.drawRRect(r,skia.Paint(Color=skia.ColorSetARGB(int(80*op),0,0,0),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,18),AntiAlias=True))
        if e.get('obrazek'):
            im=e['_img']; k=max(s/im.width(),s/im.height()); w,h=s/k,s/k; c.save(); c.clipRRect(r,True); c.drawImageRect(im,skia.Rect.MakeXYWH((im.width()-w)/2,(im.height()-h)/2,w,h),skia.Rect(-s/2,-s/2,s/2,s/2),skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear),skia.Paint(Alphaf=op)); c.restore()
        else:
            c.drawRRect(r,skia.Paint(Color=skia.ColorSetARGB(int(150*op),18,18,22),AntiAlias=True))
            col=PAL[e.get('barva','bila')]; icon(c,e['ikona'],s*.52,skia.Paint(AntiAlias=True,Alphaf=op,Shader=skia.GradientShader.MakeLinear([(-s*.3,0),(s*.3,0)],col)))
        c.drawRRect(r,skia.Paint(Color=skia.ColorSetARGB(int(120*op),255,255,255),Style=skia.Paint.kStroke_Style,StrokeWidth=2.5,AntiAlias=True))
    else:
        tb,w=e['_b']; y=e['vel']*.35; sh=e['vel']
        col=PAL[e.get('barva','bila')]; glass=e.get('barva','').startswith('sklo'); soft=e.get('vaha')=='regular'
        # stin: u mluveneho textu lehky a rozptyleny; u skla se pod pismenem vyrizne, aby zustalo pruhledne
        if glass: c.saveLayer()
        c.drawTextBlob(tb,-w/2+sh*.015,y+sh*.04,skia.Paint(Color=skia.ColorSetARGB(int((150 if soft else 90 if glass else 115)*op),0,0,0),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,max(4,sh*(.075 if soft else .05))),AntiAlias=True))
        if glass: c.drawTextBlob(tb,-w/2,y,skia.Paint(AntiAlias=True,BlendMode=skia.BlendMode.kDstOut)); c.restore()
        g=(t*.35)%2*w*1.2
        c.drawTextBlob(tb,-w/2,y,skia.Paint(AntiAlias=True,Alphaf=op,Shader=skia.GradientShader.MakeLinear([(-w/2+g,0),(w*.7+g,w*.12)],col,None,skia.TileMode.kMirror)))
    c.restore()
# ---------- kamera
def cam(t,plan,clips,hd,svih=True):
    """3x3 matice 1080p prostoru"""
    ks=plan.get('kamera',[[0,1]]); s=ks[0][1]
    for (t0,s0,*_),(t1,s1,*r) in zip(ks,ks[1:]):
        d=r[0] if r else t1-t0
        if t>=t1: s=s1
        elif t>=t1-d: s=s0+(s1-s0)*smooth((t-(t1-d))/d); break
    tx=ty=0
    for cl in clips[1:]:
        c0=cl['t0']; k=cl.get('prechod','strih')
        if k=='svih' and svih:
            if c0-.2<=t<c0: q=in4((t-c0+.2)/.2); tx+=q*760; ty+=q*420; s*=1+.35*q
            elif c0<=t<c0+.34: q=1-out5((t-c0)/.34); tx-=q*760; ty-=q*420; s*=1+.35*q
    i=min(len(hd)-1,max(0,int(t*FPS))); fx,fy=hd[i][0],hd[i][1]+260
    return np.array([[s,0,fx*(1-s)+tx],[0,s,fy*(1-s)+ty],[0,0,1]],float)
def main():
    pf=sys.argv[1]; plan=json.load(open(pf)); root=os.path.dirname(os.path.abspath(pf)); R=lambda p:p if os.path.isabs(p) else os.path.join(root,p)
    still=[float(x) for x in sys.argv[3].split(',')] if '--still' in sys.argv else None
    out=R(plan.get('vystup','vystup')); cache=root+'/.cache'; os.makedirs(out+'/resolve',exist_ok=True); os.makedirs(cache,exist_ok=True)
    clips=plan['klipy']; t=0; ms=[]
    for c in clips:
        c['n']=round((c['do']-c['od'])*FPS); c['t0']=t; t+=c['n']/FPS; c['soubor']=R(c['soubor']); ms.append(matte(c['soubor'],c['od'],c['n'],cache))
    N=sum(c['n'] for c in clips); T=N/FPS; raw=np.concatenate([heads(m) for m in ms]); hd=raw.copy(); i=0
    for c in clips:
        seg=raw[i:i+c['n']]; k=min(25,len(seg)//2*2-1); pad=np.pad(seg,((k//2,k//2),(0,0)),'edge'); hd[i:i+c['n']]=np.stack([np.convolve(pad[:,j],np.ones(k)/k,'valid') for j in (0,1)],1); i+=c['n']
    els=plan['prvky']; grp={}
    for e in els:
        if e.get('ven')=='blik': e['do']=math.ceil(e['do']*FPS-1e-6)/FPS
    for e in els: g=grp.setdefault(e.get('skupina',id(e)),[9e9,0]); g[0]=min(g[0],e['od']); g[1]=max(g[1],e['do'])
    for e in els:
        a,b=grp[e.get('skupina',id(e))]; h=np.median(hd[int(a*FPS):max(int(a*FPS)+1,min(N,int(b*FPS)))],0); e['_x']=h[0]+e.get('x',0); e['_y']=h[1]+e.get('y',0)
        if e.get('typ')=='orbit': e['_imgs']=[skia.Image.open(R(x)) for x in e['fotky']]; e['_dy']=0; continue
        if e.get('typ')=='karta':
            w=e['vel']
            if e.get('obrazek'): e['_img']=skia.Image.open(R(e['obrazek']))
        else:
            e['_b']=blob(e); w=e['_b'][1]
        # vejit se do obrazu pri kazdem zoomu behem zivota prvku (svih se nepocita)
        Ms=[cam(x,plan,clips,hd,False) for x in np.arange(e['od']+.2,max(e['od']+.21,e['do']-.1),.1)]; sm=max(M[0,0] for M in Ms)*1.025; MX=55
        if w*sm>W-2*MX:
            k=(W-2*MX)/(w*sm); e['vel']*=k; w*=k
            if e.get('typ')!='karta': e['_b']=blob(e); w=e['_b'][1]
        lo=max((MX-M[0,2])/M[0,0] for M in Ms)+w*1.025/2; hi=min((W-MX-M[0,2])/M[0,0] for M in Ms)-w*1.025/2
        e['_x']=(lo+hi)/2 if lo>hi else min(max(e['_x'],lo),hi); e['_dy']=max(0,max((95-M[1,2])/M[1,1] for M in Ms)+e['vel']*(.5 if e.get('typ')=='karta' else .36)-e['_y'])
    for e in els:  # nahore posouvat celou skupinu, ne jednotlive radky
        e['_s']=max(o['_dy'] for o in els if o is e or (o.get('skupina') and o.get('skupina')==e.get('skupina') and o.get('vrstva')==e.get('vrstva')))
    for e in els: e['_y']+=e['_s']
    surf=skia.Surface(W,H)
    def blik(e,f):
        """blikani po celych snimcich: ven='blik' 2x zhasne a zmizi; 'blikne': cas = 3x zhasne a zustane"""
        r=math.ceil(e['do']*FPS-f-1e-6)
        if e.get('ven')=='blik' and r in(2,4): return True
        return 'blikne' in e and f-round(e['blikne']*FPS) in(0,2,4)
    def layer(name,f):
        act=[e for e in els if (e.get('typ')=='orbit' or e.get('vrstva','vpredu')==name) and e['od']-.04<=f/FPS+.04 and f/FPS<e['do']+.04]
        act=[e for e in act if not blik(e,f)]
        if not act: return None
        t=f/FPS; mv=any(e.get('typ')=='orbit' or t<e['od']+.36 or t>e['do']-.24 for e in act) or moving(f); n=sub(f) if mv else 1; acc=0
        for k in range(n):
            tt=t+(k/n*.8/FPS if n>1 else 0); c=surf.getCanvas(); c.clear(0); c.save(); M=cam(tt,plan,clips,hd); c.concat(skia.Matrix(M.flatten().tolist()))
            for e in act: orbit(c,e,t+(tt-t)*.4,name,hd) if e.get('typ')=='orbit' else draw(c,e,tt)
            c.restore(); acc=acc+surf.toarray(colorType=skia.kRGBA_8888_ColorType,alphaType=skia.kPremul_AlphaType).astype(np.float32)if hasattr(skia,'kPremul_AlphaType') else 0
        return acc/n/255
    def sub(f): return 40 if any(-.22<f/FPS-c['t0']<.2 for c in clips[1:] if c.get('prechod')=='svih') else 16
    def moving(f): return np.abs(cam(f/FPS,plan,clips,hd)-cam((f+.8)/FPS,plan,clips,hd)).max()>4
    def warp(img,f,k):
        S=np.diag([1/k,1/k,1.]); n=sub(f) if moving(f) else 1; acc=0
        for j in range(n):
            M=cam((f+j/n*.8)/FPS,plan,clips,hd)@S; acc=acc+cv2.warpAffine(img,M[:2],(W,H),flags=cv2.INTER_AREA if k==1 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        return acc/n
    enc=lambda p,fmt,*a:subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt',fmt,'-s',f'{W}x{H}','-r',str(FPS),'-i','-',*a,p],stdin=subprocess.PIPE)
    tag=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709']
    if not still:
        eb=enc(out+'/resolve/zaklad_log.mov','rgb48le','-vf','scale=out_color_matrix=bt709','-c:v','prores_ks','-profile:v','3','-pix_fmt','yuv422p10le',*tag)
        eg=enc(out+'/resolve/grafika_alpha.mov','rgba64le','-vf','scale=out_color_matrix=bt709','-c:v','prores_ks','-profile:v','4444','-pix_fmt','yuva444p10le','-alpha_bits','16',*tag)
        ep=enc(cache+'/v.mp4','rgb24','-vf','scale=out_color_matrix=bt709','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p',*tag)
    f=0
    for c,m in zip(clips,ms):
        for j,fr in enumerate(frames(c['soubor'],c['od'],c['n'],W*2,H*2,'rgb48le',np.uint16)):
            if still and not any(abs(f/FPS-s)<.5/FPS for s in still): f+=1; continue
            base=warp(cv2.GaussianBlur(fr,(3,3),0),f,2)/65535; a=np.clip(warp(m[j],f,1)/255,0,1)[...,None]
            g=np.zeros((H,W,4),np.float32); bk=layer('vzadu',f); fg=layer('vpredu',f)
            if bk is not None: g=bk*(1-a)
            if fg is not None: g=fg+g*(1-fg[...,3:])
            pv=np.clip(g[...,:3]+base*(1-g[...,3:]),0,1)
            if still: cv2.imwrite(f'{cache}/still_{f/FPS:05.2f}.jpg',(pv[...,::-1]*255).astype(np.uint8))
            else:
                st=np.concatenate([np.where(g[...,3:]>1e-4,g[...,:3]/np.maximum(g[...,3:],1e-4),0),g[...,3:]],2)
                eb.stdin.write((np.clip(base,0,1)*65535).astype(np.uint16).tobytes()); eg.stdin.write((np.clip(st,0,1)*65535).astype(np.uint16).tobytes()); ep.stdin.write((pv*255+.5).astype(np.uint8).tobytes())
            f+=1
    if still: return
    for p in (eb,eg,ep): p.stdin.close(); assert p.wait()==0
    # ---------- zvuk
    L=int(T*SR); voice=np.zeros(L); fx=np.zeros((L,2)); mus=np.zeros((L,2))
    for c in clips:
        x=cache+'/a.wav'; run(['ffmpeg','-v','error','-y','-ss',str(c['od']),'-t',str(c['n']/FPS),'-i',c['soubor'],'-map','0:a:0','-ac','1','-ar',str(SR),'-af','highpass=f=85,afftdn=nr=10:nf=-50,acompressor=threshold=-32dB:ratio=3:attack=8:release=120',x])
        y,_=sf.read(x); y=y[:c['n']*SR//FPS]; n=int(.012*SR); y[:n]*=np.linspace(0,1,n); y[-n:]*=np.linspace(1,0,n); i=int(c['t0']*SR)
        act=np.sqrt(np.convolve(y**2,np.ones(4800)/4800,'same')); lv=np.sqrt((y[act>np.percentile(act,50)]**2).mean()); y=np.tanh(y*(.13/lv)*1.0); voice[i:i+len(y)]+=y[:L-i]
    def put(name,t,db):
        y,sr=sf.read(f'{HERE}/sfx/{name}.wav',always_2d=True); env=np.convolve(np.abs(y).max(1),np.ones(480)/480,'same'); pk=int(env.argmax()); y=y/(np.abs(y).max()+1e-6)*10**(db/20)
        a=max(0,pk-int(.35*SR)); y=y[a:pk+int(1.2*SR)].copy(); n=int(.3*SR); y[-n:]*=np.linspace(1,0,min(n,len(y)))[-len(y[-n:]):,None]; n=min(len(y),int(.02*SR)); y[:n]*=np.linspace(0,1,n)[:,None]
        s=int(t*SR)-(pk-a)
        if s<0: y=y[-s:]; s=0
        y=y[:L-s]; fx[s:s+len(y)]+=y
    for e in els:
        if e.get('sfx'): put(e['sfx'],e['od']+.07,e.get('sfx_db',-17))
    for s in plan.get('sfx',[]): put(*s)
    if plan.get('hudba'):
        y,_=sf.read(R(plan['hudba']['soubor']),always_2d=True); s=int(plan['hudba'].get('od',0)*SR); y=y[s:s+L]; mus[:len(y)]=y/np.sqrt((y**2).mean())*10**(plan['hudba'].get('db',-38)/20); n=int(.5*SR); mus[-n:]*=np.linspace(1,0,n)[:,None]
    v2=np.repeat(voice[:,None],2,1)
    for n,y in(('hlas',v2),('sfx',fx),('hudba',mus)): sf.write(f'{out}/resolve/{n}.wav',np.clip(y,-1,1),SR,'PCM_24')
    sf.write(cache+'/mix.wav',v2+fx+mus,SR,'FLOAT')
    run(['ffmpeg','-v','error','-y','-i',cache+'/v.mp4','-i',cache+'/mix.wav','-c:v','copy','-af','loudnorm=I=-14:TP=-1.5:LRA=9','-ar','48000','-c:a','aac','-b:a','256k','-movflags','+faststart',out+'/nahled.mp4'])
    print('hotovo',out,f'{T:.2f}s')
main()
