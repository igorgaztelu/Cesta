import json,os,time,urllib.request
def get(url,raw=False):
    for t in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"CestaBarata (uso personal)"}),timeout=30).read()
            time.sleep(.3)
            return r.decode() if raw else json.loads(r)
        except Exception:
            if t==2: raise
            time.sleep(3)
UN={"l":("L",1),"100ml":("L",10),"litro":("L",1),"1l":("L",1),"kg":("kg",1),"kilo":("kg",1),"1kg":("kg",1),"100g":("kg",10),"100gr":("kg",10),"100gr.":("kg",10),"100ml.":("L",10)}
def P(chain,name,cat,price,up,unit,img):
    u,f=UN.get(str(unit).lower().replace(" ",""),("ud",1))
    return {"s":chain,"n":name,"c":cat,"p":float(price),"up":round(float(up)*f,3),"u":u,"i":img}
def mercadona():
    api="https://tienda.mercadona.es/api/categories/"
    wh="?lang=es&wh="+os.getenv("ALMACEN","bcn1")
    for sec in get(api+wh)["results"]:
        for c in sec["categories"]:
            for sub in get(f"{api}{c['id']}/{wh}").get("categories",[]):
                for p in sub.get("products",[]):
                    x=p["price_instructions"]
                    yield P("Mercadona",p["display_name"],sec["name"],x["unit_price"],x.get("reference_price") or x["bulk_price"],x.get("reference_format"),p.get("thumbnail"))
def aktios(chain,host):
    api=f"https://{host}/api/rest/V1.0"
    top={}
    def walk(n,name):
        top[n["id"]]=name
        for k in n.get("subcategories") or []: walk(k,name)
    for n in get(api+"/shopping/category/menu/"): walk(n,n["name"])
    off,more=0,True
    while more:
        d=get(f"{api}/catalog/product?limit=100&offset={off}")
        for p in d["products"]:
            pr={x["id"]:x["value"] for x in p["priceData"]["prices"]}
            v=pr.get("OFFER_PRICE") or pr.get("PRICE")
            if not v: continue
            info=p["productData"]
            name=(info.get("description") or info.get("name"))+" "+((info.get("brand") or {}).get("name") or "")
            cat=next((top[c["id"]] for c in p["categories"] if c["id"] in top),"Otros")
            media=p.get("media") or [{}]
            yield P(chain,name,cat,v["centAmount"],v["centUnitAmount"],p["priceData"]["unitPriceUnitType"],media[0].get("url") or info.get("imageURL"))
        more=d["hasMore"]; off+=100
def consum(): return aktios("Consum","tienda.consum.es")
def bm(): return aktios("BM","www.online.bmsupermercados.es")
def amara(): return aktios("Super Amara","www.online.superamara.com")
def dia():
    site="https://www.dia.es"
    html=get(site+"/huevos-leche-y-mantequilla/c/L108",True)
    start=html.index('{',html.index('"categoriesData":'))
    for a in json.JSONDecoder().raw_decode(html[start:])[0]["categories"]:
        for b in a.get("children") or []:
            if b["id"]==a["id"]: continue
            page,pages=1,1
            while page<=pages:
                try: d=get(f"{site}/api/v1/plp-back/reduced{b['link']}?page={page}")
                except Exception as e: print("Dia omite",b["link"],e); break
                pages=d.get("pagination",{}).get("total_pages",1); page+=1
                for p in d.get("plp_items",[]):
                    x=p.get("prices")
                    if x: yield P("Dia",p["display_name"],a["name"],x["price"],x["price_per_unit"],x.get("measure_unit"),site+p["image"])
out={}
for f in (mercadona,consum,dia,bm,amara):
    try:
        items=list(f())
        for p in items: out[(p["s"],p["n"],p["p"])]=p
        print(f.__name__,len(items))
    except Exception as e: print("FALLO",f.__name__,e)
if not out: raise SystemExit("Ningún supermercado respondió")
os.makedirs("web",exist_ok=True)
json.dump(list(out.values()),open("web/data.json","w"),ensure_ascii=False)
