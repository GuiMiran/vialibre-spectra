import json, random, datetime as dt, sys, os
random.seed(7)
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
# Plano sintético (no es cartografía real)
base={"land":{
 "esp":"M120,120 L860,90 L940,300 L900,620 L700,800 L300,820 L140,640 L90,380 Z",
 "fra":"M500,-40 L980,-40 L960,80 L560,70 Z",
 "and":"M610,75 L640,75 L640,95 L610,95 Z",
 "mar":"M180,840 L320,840 L300,900 L170,890 Z",
 "prt":"M40,200 L110,200 L120,640 L30,650 Z"},
 "corr":[[[200,300],[480,420],[820,260]],[[480,420],[470,760]]],
 "principales":[{"n":"Madrid","x":480,"y":420},{"n":"Barcelona","x":840,"y":250},{"n":"Valencia","x":730,"y":520},{"n":"Sevilla","x":330,"y":720},{"n":"A Coruña","x":170,"y":150},{"n":"Bilbao","x":480,"y":130}]}
est={
 "60000":{"n":"Madrid-Pta. Atocha","prov":"Madrid","x":480,"y":420},
 "71801":{"n":"Barcelona-Sants","prov":"Barcelona","x":840,"y":250},
 "79300":{"n":"Girona","prov":"Girona","x":880,"y":200},
 "65000":{"n":"València Joaquín Sorolla","prov":"València/Valencia","x":730,"y":520},
 "51003":{"n":"Sevilla-Santa Justa","prov":"Sevilla","x":330,"y":720},
 "50500":{"n":"Córdoba","prov":"Córdoba","x":380,"y":650},
 "31412":{"n":"A Coruña","prov":"A Coruña","x":170,"y":150},
 "13200":{"n":"Bilbao-Abando","prov":"Bizkaia","x":480,"y":130},
 "70600":{"n":"Zaragoza-Delicias","prov":"Zaragoza","x":640,"y":300},
 "99999":{"n":"Apeadero sin provincia","x":600,"y":600}}
codes=list(est)
red={"r1":[[480,420,840,250],[480,420,330,720],[480,420,730,520],[480,420,170,150],[480,420,480,130],[840,250,880,200]],
     "r2":[[480,420,840,250],[480,420,330,720],[480,420,730,520],[480,420,170,150],[480,420,480,130],[840,250,880,200],[480,420,640,300],[640,300,840,250]]}
tipos=[2,25,28,3,11,10,13,4,14,15,16,18,99]
gen=dt.datetime(2026,12,17,10,15,0,tzinfo=dt.timezone.utc)
def iso(t): return t.isoformat().replace("+00:00","Z")
trenes=[]
for i in range(40):
    o,d=random.sample(codes[:-1],2) if i!=5 else ("60000","99999")
    a,s=random.sample(codes[:-1],2)
    ret=random.choice([-3,0,0,2,4,5,7,9,14,15,18,25,40])
    t={"n":f"{random.randint(0,9)}{random.randint(1000,9999)}"[:5].rjust(5,"0"),"p":tipos[i%len(tipos)],
       "x":random.randint(150,880),"y":random.randint(120,780),"ret":ret,
       "ori":o,"des":d,"ant":a,"sig":s,"lleg":f"{random.randint(0,23):02d}:{random.choice(['00','15','30','45','55'])}",
       "kmh":random.choice([0,2,80,150,240,None]),"acc":random.choice([0,1])}
    if t["kmh"] is None: del t["kmh"]
    if i%3: 
        t["ts"]=int((gen-dt.timedelta(seconds=random.randint(5,50))).timestamp()*1000)
        t["vx"]=round(random.uniform(-3,3),2); t["vy"]=round(random.uniform(-3,3),2)
    if i%4==0: t["hs"]=f"{random.randint(0,23):02d}:{random.randint(0,59):02d}"
    trenes.append(t)
trenes[0].update({"n":"00612","p":2,"des":"79300","ret":15}) # cero inicial conservado
def estado(ver,gen,ok=True,edad=30):
    return {"trenes":trenes,"est":est,"fuentes":{"renfe":{"ok":ok,"hora":iso(gen-dt.timedelta(seconds=edad))}},
            "red":ver,"flotaHora":iso(gen-dt.timedelta(seconds=edad)),"generado":iso(gen),"sinPosicion":3}
json.dump(base,open(f"{out}/base.json","w"),ensure_ascii=False)
for k,v in red.items(): json.dump(v,open(f"{out}/red-{k}.json","w"))
json.dump(estado("r1",gen),open(f"{out}/estado-vivo.json","w"),ensure_ascii=False)
json.dump(estado("r2",gen),open(f"{out}/estado-r2.json","w"),ensure_ascii=False)
json.dump(estado("r1",gen,ok=False),open(f"{out}/estado-caida.json","w"),ensure_ascii=False)
json.dump(estado("r1",gen,edad=400),open(f"{out}/estado-antiguo.json","w"),ensure_ascii=False)
print("ok",len(trenes))
