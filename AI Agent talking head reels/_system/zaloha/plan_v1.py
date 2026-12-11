import json,glob
E=[]
def p(text,od,do,x,y,vel,**k): E.append(dict(text=text,od=od,do=do,x=x,y=y,vel=vel,**k))
def karta(ikona,od,do,x,y,vel=250,**k): E.append(dict(typ='karta',ikona=ikona,od=od,do=do,x=x,y=y,vel=vel,vrstva='vzadu',**k))
def titulky(ws,y=400,vel=84,konec=None):
    for i,(w,t) in enumerate(ws): p(w,t,ws[i+1][1] if i+1<len(ws) else konec,0,y,vel,vaha='regular',dovnitr='strih',ven='strih',proklad=-.02,skupina=f't{ws[0][1]}')
# 1) HOOK
h=dict(vrstva='vzadu',skupina='hook',ven='blik')
p('Kdybych dnes',.12,2.55,-90,-205,102,vaha='regular',sfx='whoosh_soft1',**h)
p('kupoval',.66,2.55,150,-124,96,vaha='regular',dovnitr='zprava',**h)
p('investiční',1.1,2.55,0,20,250,barva='zluta',kurziva=True,dovnitr='zdola',sfx='whoosh_fast',sfx_db=-14,**h)
p('byt v',1.76,2.55,-215,335,84,vaha='regular',skupina='hook',ven='blik')
p('Brně',1.94,2.55,40,455,190,barva='sklo',dovnitr='prolnuti',skupina='hook',ven='blik',sfx='text_pop',sfx_db=-20)
# 2) 3 veci
p('zajímaly by mě',2.6,4.2,-60,275,74,vaha='regular',skupina='tri',sfx='whoosh_soft2')
p('3 věci',3.38,4.2,0,425,230,barva='ruzova',skupina='tri',sfx='whoosh_fast',sfx_db=-15)
# 3) lokalita / dispozice / vynos
k=dict(skupina='body')
karta('spendlik',4.3,6.62,-330,60,rotace=-6,dovnitr='pop',barva='bila',ven='prolnuti',sfx='pop',sfx_db=-18,**k)
karta('pudorys',5.28,6.62,330,60,rotace=6,dovnitr='pop',barva='bila',ven='prolnuti',sfx='pop',sfx_db=-18,**k)
karta('graf',6.1,6.62,0,-120,dovnitr='pop',ven='prolnuti',**k) if 0 else None
p('lokalita',4.28,5.24,0,420,190,barva='sklo',sfx='whoosh_soft3',**k)
p('dispozice',5.28,6.0,0,420,190,barva='sklo_teple',sfx='whoosh_soft1',**k)
p('a',5.98,6.8,-250,300,84,vaha='regular',ven='strih',**k)
p('výnos',6.2,6.8,0,425,250,barva='sklo',ven='strih',blikne=6.44,sfx='hit_low',sfx_db=-12,**k)
# 4) byt
E.append(dict(typ='orbit',fotky=sorted(glob.glob('fotky/*.jpg')),od=7.3,do=10.3,vel=225,pomer=1.12,polomer=390,y=520,otacky=.2))
titulky([('A právě',6.86),('proto',7.44),('vám dnes',7.64),('představím',8.08)],konec=8.54,y=325,vel=80)
b=dict(vrstva='vzadu',skupina='byt',ven='blik')
p('prostorný byt',8.54,10.18,-30,-185,104,vaha='regular',sfx='whoosh_soft2',**b)
p('2+',9.32,10.18,-290,25,340,barva='ruzova',dovnitr='zoom',proklad=.04,sfx='hit_low',sfx_db=-11,**b)
p('1',9.6,10.18,262,25,340,barva='ruzova',dovnitr='zoom',in_s=.2,out_s=.1,**b)
p('na ulici',10.16,11.3,-230,375,78,vaha='regular',skupina='ul',sfx='whoosh_soft3')
p('Bratislavská',10.5,11.3,0,495,200,barva='zluta',kurziva=True,skupina='ul',sfx='whoosh_fast',sfx_db=-15)
p('nedaleko centra',11.34,12.84,0,-225,100,vaha='regular',vrstva='vzadu',skupina='br',ven='prolnuti',sfx='whoosh_soft1')
p('Brna',12.16,12.84,0,-45,330,vrstva='vzadu',skupina='br',barva='sklo_teple',proklad=-.02,dovnitr='zdola',ven='prolnuti',blikne=12.48,sfx='hit_low',sfx_db=-13)
json.dump(dict(vystup='vystup',klipy=[
 dict(soubor='raw footage/DJI_20261203100502_0111_D (kopie).MP4',od=3.2,do=10.0),
 dict(soubor='raw footage/DJI_20261203103341_0121_D (kopie).MP4',od=2.16,do=8.2,prechod='svih')],
 kamera=[[0,1.1],[1.1,1.0,.7],[2.6,1.0],[4.2,1.06],[4.5,1.22,.3],[6.15,1.26],[6.4,1.45,.25],[6.8,1.48],[6.801,1.18,.001],[8.6,1.22],[9.0,1.0,.45],[10.0,1.02],[10.5,1.15,.35],[11.3,1.17],[11.65,1.0,.35],[12.84,1.0]],
 sfx=[['whoosh_pan',6.82,-11],['whoosh_soft2',7.6,-13],['whoosh_soft3',10.1,-15],['riser',1.12,-24]],hudba=dict(soubor='../_system/hudba/real_estate_luxury.wav',od=8,db=-37),prvky=E),open('plan.json','w'),ensure_ascii=False,indent=1)
