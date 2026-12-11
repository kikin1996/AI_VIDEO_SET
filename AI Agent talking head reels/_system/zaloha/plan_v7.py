import json,glob
E=[]
KURZIVA=True  # Regular text kurzivou jako v referenci; False = rovne
def p(text,od,do,y,vel,**k): E.append(dict(text=text,od=od,do=do,y=y,vel=vel,**k))
Y=118  # jedine misto pro Regular text: na hrudi pod bradou, at oci neskacou
B=dict(dovnitr='tracking',ven='tracking')  # Luxe Tracking: pismena se sjedou z rozestupu, pri odchodu stahnou  # velke slovo prileti z boku s hrubym rozmazanim
def nad(text,od,do,vel,vys=0,**k): p(text,od,do,(.1-vys)*vel,vel,vrstva='vzadu',**{**B,**k})  # za hlavou
def hrud(text,od,do,vel,y=0,**k): p(text,od,do,Y+60+vel*.62+y,vel,**{**B,**k})  # na hrudi
def spolu(m,t1,v,t2,do,vel,mv=84,barva='zluta',ven='tracking',vyska=.7,zanor=.16,odsad=.05,**k):
    """sestava jako v referenci: maly radek zastrceny vlevo nahore do velkeho slova. Zlute slovo ho prekryva, u skla je maly navrchu."""
    g=dict(skupina=v,ven=ven); a=lambda:p(m,t1,do,0,mv,vaha='regular',kurziva=KURZIVA,do_slova=v,vyska=vyska,zanor=zanor,odsad=odsad,dovnitr='luxe',in_s=.45,zvuk='vzduch',**{**g,'ven':'luxe' if ven=='tracking' else ven}); b=lambda:hrud(v,t2,do,vel,barva=barva,**g,**k)
    (b(),a()) if barva.startswith('sklo') else (a(),b())
def karta(ikona,od,do,x,**k): E.append(dict(typ='karta',ikona=ikona,od=od,do=do,x=x,y=95,vel=226,zvuk='slovo',zvuk_db=-17,vrstva='vzadu',skupina='karty',dovnitr='pop',**k))
def titulky(ws,konec,y=Y,vel=80):
    for i,(w,t) in enumerate(ws): p(w,t,ws[i+1][1] if i+1<len(ws) else konec,y,vel,vaha='regular',kurziva=KURZIVA,dovnitr='luxe',in_s=.3,ven='strih',skupina=f't{ws[0][1]}',zvuk='slovo',pan=.15*(-1)**i)
# 1) hook
titulky([('Kdybych dnes',-.2),('kupoval',.66)],1.7)
nad('investiční byt',-1,2.55,150,vys=.1,barva='zluta',pismo='serif',kurziva=True,dovnitr='strih',ven='flicker',zare=1,lesk=1.05)  # hook stoji uz na prvnim snimku
hrud('v Brně',1.9,2.55,214,barva='sklo',ven='flicker',zvuk='nastup')
# 2) 3 veci
spolu('zajímaly by mě',2.6,'3 věci',3.36,4.2,240,sablona='{} věci',pocitat=[0,3],delka=.5,mv=82,zanor=-.05,zvuk='duraz',zvuk_db=-11)
# 3) lokalita, dispozice, vynos: sklo na hrudi, karty soumerne vedle hlavy
karta('spendlik',4.3,6.24,-312,rotace=-5)
karta('pudorys',5.28,6.24,312,rotace=5)
hrud('lokalita',4.28,5.24,214,barva='sklo',zvuk='nastup',pan=-.2)
hrud('dispozice',5.28,6.16,190,barva='sklo',zvuk='nastup',pan=.2)
hrud('výnos',6.2,6.8,256,barva='sklo',dovnitr='flicker',in_s=.5,ven='strih',zare=1,zvuk='duraz')
# 4) byt
E.append(dict(typ='orbit',fotky=sorted(glob.glob('fotky/*.jpg')),od=7.3,do=10.3,vel=250,pomer=1.15,polomer=430,y=400,otacky=.2))
titulky([('A právě',6.86),('proto',7.44),('vám dnes',7.64),('představím',8.08)],8.54)
titulky([('prostorný',8.54),('byt',9.1)],10.18)
nad('2+1',9.32,10.18,350,vys=.04,barva='zluta',proklad=0,ven='flicker',zare=1,zvuk='dopad')
spolu('na ulici',10.2,'Bratislavská',10.5,11.3,152,mv=78,barva='sklo',zvuk='nastup')
spolu('nedaleko centra',11.34,'Brna',12.12,12.84,290,mv=82,barva='sklo',dovnitr='flicker',in_s=.6,ven='strih',zvuk='duraz')
json.dump(dict(vystup='vystup',klipy=[
 dict(soubor='raw footage/DJI_20261203100502_0111_D (kopie).MP4',od=3.2,do=10.0),
 dict(soubor='raw footage/DJI_20261203103341_0121_D (kopie).MP4',od=2.16,do=8.2,prechod='svih')],
 # nasobky nejmensiho prirezu, ktery drzi postavu ve stredu
 kamera=[[0,1.1],[1.15,1.0,.8],[2.6,1.02],[3.5,1.08,.3],[4.2,1.1],[4.45,1.18,.3],[5.2,1.2],[5.45,1.27,.3],[6.15,1.29],[6.4,1.42,.25],[6.8,1.45],[6.801,1.1,.001],[8.5,1.13],[9.0,1.0,.5],[10.1,1.02],[10.55,1.08,.35],[11.3,1.09],[11.7,1.0,.4],[12.84,1.03]],
 svihy=[10.96],zvuky=[['duraz',1.12,-10],['svih',10.96,-14],['riser',6.78,-15],['svih',6.8,-9],['dopad',6.84,-10],['foto',7.42,-20,-.4],['foto',7.62,-22,.4],['foto',7.82,-23,-.2],['vzduch',8.9,-20,.3],['riser',9.3,-24],['vzduch',10.12,-17,-.3]],
 hudba=dict(soubor='../_system/hudba/real_estate_luxury.wav',od=5.41,db=-31,
  prubeh=[[0,-3,.15],[2.5,-3,.25],[2.55,-12,0],[3.3,-6,0],[3.4,-2,.4],[6.1,-3,.5],[6.2,-14,0],[6.78,-20,0],[6.82,1,1],[9.05,1,1],[9.12,-22,0],[9.32,-22,0],[9.36,2,1],[12.84,1,1]]),prvky=E),open('plan.json','w'),ensure_ascii=False,indent=1)
