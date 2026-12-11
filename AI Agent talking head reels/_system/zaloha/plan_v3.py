import json,glob
E=[]
def p(text,od,do,y,vel,**k): E.append(dict(text=text,od=od,do=do,y=y,vel=vel,**k))
Y=150  # jedine misto pro Regular text: na hrudi pod bradou, at oci neskacou
def maly(text,od,do,vel=80,**k): p(text,od,do,Y,vel,vaha='regular',zvuk='vzduch',**k)
def nad(text,od,do,vel,vys=0,**k): p(text,od,do,(.1-vys)*vel,vel,vrstva='vzadu',**k)  # velke slovo za hlavou
def hrud(text,od,do,vel,**k): p(text,od,do,Y+vel*.8+34,vel,**k)  # velke slovo pod malym radkem
def karta(ikona,od,do,x,**k): E.append(dict(typ='karta',ikona=ikona,od=od,do=do,x=x,y=95,vel=226,zvuk='slovo',zvuk_db=-17,vrstva='vzadu',skupina='karty',dovnitr='pop',**k))
def titulky(ws,konec,y=Y,vel=80):
    for i,(w,t) in enumerate(ws): p(w,t,ws[i+1][1] if i+1<len(ws) else konec,y,vel,vaha='regular',dovnitr='zleva',draha=110,in_s=.16,ven='strih',skupina=f't{ws[0][1]}',zvuk='slovo',pan=.15*(-1)**i)
# 1) hook
titulky([('Kdybych dnes',.1),('kupoval',.66)],1.7)
nad('investiční',1.1,2.55,178,barva='zluta',kurziva=True,ven='blik',zvuk='duraz')
maly('byt v',1.74,2.55,ven='blik',skupina='brne')
hrud('Brně',1.94,2.55,230,skupina='brne',barva='sklo',ven='blik',zvuk='nastup')
# 2) 3 veci
maly('zajímaly by mě',2.6,4.2,skupina='tri')
hrud('3 věci',3.38,4.2,230,skupina='tri',barva='zluta',zvuk='duraz',zvuk_db=-11)
# 3) lokalita, dispozice, vynos: sklo na hrudi, karty soumerne vedle hlavy
karta('spendlik',4.3,6.24,-312,rotace=-5)
karta('pudorys',5.28,6.24,312,rotace=5)
hrud('lokalita',4.28,5.24,232,barva='sklo',zvuk='nastup',pan=-.2)
hrud('dispozice',5.28,6.16,204,barva='sklo',zvuk='nastup',pan=.2)
hrud('výnos',6.2,6.8,280,barva='sklo',ven='strih',blikne=6.44,zvuk='duraz')
# 4) byt
E.append(dict(typ='orbit',fotky=sorted(glob.glob('fotky/*.jpg')),od=7.3,do=10.3,vel=250,pomer=1.15,polomer=430,y=400,otacky=.2))
titulky([('A právě',6.86),('proto',7.44),('vám dnes',7.64),('představím',8.08)],8.54)
maly('prostorný byt',8.54,10.18,ven='blik')
nad('2+1',9.32,10.18,350,vys=.04,barva='zluta',proklad=0,dovnitr='zoom',in_s=.3,ven='blik',zvuk='dopad')
maly('na ulici',10.2,11.3,skupina='ul')
hrud('Bratislavská',10.5,11.3,150,skupina='ul',barva='sklo',zvuk='nastup')
maly('nedaleko centra',11.34,12.84,ven='strih',skupina='br')
hrud('Brna',12.14,12.84,290,skupina='br',barva='sklo',blikne=12.48,ven='strih',zvuk='duraz')
json.dump(dict(vystup='vystup',klipy=[
 dict(soubor='raw footage/DJI_20261203100502_0111_D (kopie).MP4',od=3.2,do=10.0),
 dict(soubor='raw footage/DJI_20261203103341_0121_D (kopie).MP4',od=2.16,do=8.2,prechod='svih')],
 # nasobky nejmensiho prirezu, ktery drzi postavu ve stredu
 kamera=[[0,1.1],[1.15,1.0,.8],[2.6,1.02],[3.5,1.08,.3],[4.2,1.1],[4.45,1.18,.3],[5.2,1.2],[5.45,1.27,.3],[6.15,1.29],[6.4,1.42,.25],[6.8,1.45],[6.801,1.1,.001],[8.5,1.13],[9.0,1.0,.5],[10.1,1.02],[10.55,1.08,.35],[11.3,1.09],[11.7,1.0,.4],[12.84,1.03]],
 zvuky=[['riser',6.78,-15],['svih',6.8,-9],['dopad',6.84,-10],['foto',7.42,-20,-.4],['foto',7.62,-22,.4],['foto',7.82,-23,-.2],['vzduch',8.9,-20,.3],['riser',9.3,-24],['vzduch',10.12,-17,-.3]],
 hudba=dict(soubor='../_system/hudba/real_estate_luxury.wav',od=5.41,db=-31,
  prubeh=[[0,-3,.15],[2.5,-3,.25],[2.55,-12,0],[3.3,-6,0],[3.4,-2,.4],[6.1,-3,.5],[6.2,-14,0],[6.78,-20,0],[6.82,1,1],[9.05,1,1],[9.12,-22,0],[9.32,-22,0],[9.36,2,1],[12.84,1,1]]),prvky=E),open('plan.json','w'),ensure_ascii=False,indent=1)
