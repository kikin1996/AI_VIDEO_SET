import json,glob
E=[]
def p(text,od,do,y,vel,**k): E.append(dict(text=text,od=od,do=do,y=y,vel=vel,**k))
def nad(maly,t1,velky,t2,do,vel=270,m=84,sk='',**k):
    """za postavou: velke slovo nad hlavou (hlava kryje jen spodek), maly uvod presne nad nim"""
    z={a:k.pop(a) for a in('ven','mezera') if a in k}; g=dict(vrstva='vzadu',skupina=sk or velky,ven=z.get('ven','prolnuti')); b=(.1-k.pop('vys',0))*vel
    if maly: p(maly,t1,do,b-vel*z.get('mezera',.86)-m*.1,m,vaha='regular',zvuk='vzduch',**g)
    p(velky,t2,do,b,vel,**g,**k)
def hrud(maly,t1,velky,t2,do,vel=200,m=76,sk='',y=150,**k):
    """pred postavou na hrudi: maly uvod a pod nim velke slovo"""
    g=dict(skupina=sk or velky,ven=k.pop('ven','prolnuti'))
    if maly: p(maly,t1,do,y,m,vaha='regular',zvuk='vzduch',**g)
    p(velky,t2,do,y+vel*.8+34,vel,**g,**k)
def titulky(ws,konec,y=170,vel=82):
    for i,(w,t) in enumerate(ws): p(w,t,ws[i+1][1] if i+1<len(ws) else konec,y,vel,vaha='regular',dovnitr='zleva',draha=110,in_s=.16,ven='strih',skupina=f't{ws[0][1]}',zvuk='slovo',pan=.15*(-1)**i)
# 1) hook
nad('Kdybych dnes kupoval',.08,'investiční',1.1,2.55,vel=178,m=79,mezera=.98,sk='hook',barva='zluta',kurziva=True,ven='blik',zvuk='duraz')
hrud('byt v',1.74,'Brně',1.94,2.55,vel=210,sk='hook2',barva='sklo',ven='blik',zvuk='nastup')
# 2) 3 veci
hrud('zajímaly by mě',2.6,'3 věci',3.38,4.2,vel=230,barva='zluta',zvuk='duraz',zvuk_db=-11)
# 3) lokalita, dispozice, vynos: stejne misto, stejna velikost, kazde slovo bliz
nad('',0,'lokalita',4.28,5.24,vel=250,barva='sklo',zvuk='nastup',pan=-.2)
nad('',0,'dispozice',5.28,6.16,vel=204,barva='sklo',zvuk='nastup',pan=.2)
nad('',0,'výnos',6.2,6.8,vel=300,barva='zluta',ven='strih',blikne=6.44,zvuk='duraz')
# 4) byt
E.append(dict(typ='orbit',fotky=sorted(glob.glob('fotky/*.jpg')),od=7.3,do=10.3,vel=250,pomer=1.15,polomer=430,y=400,otacky=.2))
titulky([('A právě',6.86),('proto',7.44),('vám dnes',7.64),('představím',8.08)],8.54)
nad('prostorný byt',8.54,'2+1',9.32,10.18,vel=350,m=92,mezera=.8,barva='zluta',proklad=0,dovnitr='zoom',in_s=.3,vys=.04,ven='blik',zvuk='dopad')
hrud('na ulici',10.16,'Bratislavská',10.5,11.3,vel=149,barva='sklo',zvuk='nastup')
nad('nedaleko centra',11.34,'Brna',12.14,12.84,vel=340,m=92,barva='sklo',blikne=12.48,ven='strih',zvuk='duraz')
json.dump(dict(vystup='vystup',klipy=[
 dict(soubor='raw footage/DJI_20261203100502_0111_D (kopie).MP4',od=3.2,do=10.0),
 dict(soubor='raw footage/DJI_20261203103341_0121_D (kopie).MP4',od=2.16,do=8.2,prechod='svih')],
 # nasobky nejmensiho prirezu, ktery drzi postavu ve stredu
 kamera=[[0,1.1],[1.15,1.0,.8],[2.6,1.02],[3.5,1.08,.3],[4.2,1.1],[4.45,1.18,.3],[5.2,1.2],[5.45,1.27,.3],[6.15,1.29],[6.4,1.42,.25],[6.8,1.45],[6.801,1.1,.001],[8.5,1.13],[9.0,1.0,.5],[10.1,1.02],[10.55,1.08,.35],[11.3,1.09],[11.7,1.0,.4],[12.84,1.03]],
 zvuky=[['riser',6.78,-15],['svih',6.8,-9],['dopad',6.84,-10],['foto',7.42,-20,-.4],['foto',7.62,-22,.4],['foto',7.82,-23,-.2],['vzduch',8.9,-20,.3],['riser',9.3,-24],['vzduch',10.12,-17,-.3]],
 hudba=dict(soubor='../_system/hudba/real_estate_luxury.wav',od=5.41,db=-31,
  prubeh=[[0,-3,.15],[2.5,-3,.25],[2.55,-12,0],[3.3,-6,0],[3.4,-2,.4],[6.1,-3,.5],[6.2,-14,0],[6.78,-20,0],[6.82,1,1],[9.05,1,1],[9.12,-22,0],[9.32,-22,0],[9.36,2,1],[12.84,1,1]]),prvky=E),open('plan.json','w'),ensure_ascii=False,indent=1)
