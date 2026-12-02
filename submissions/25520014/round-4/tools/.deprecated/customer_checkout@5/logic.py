import httpx,json,re,time

SYN={'달걀':'계란','egg':'계란','eggs':'계란','물':'생수','water':'생수','삼다수':'생수','kimchi':'김치','namul':'나물','spinach':'시금치','tofu':'두부','salad':'샐러드','greens':'샐러드','상추':'샐러드','채소':'샐러드','apple':'사과','apples':'사과','milk':'우유','rice':'쌀'}
ENDS=('이에요','예요','있어요','있나요','주세요','은','는','이','가','을','를','요','도','좀')

def toks(text):
    out=[]
    for w in re.findall(r'[A-Za-z0-9가-힣_-]+',text.lower()):
        cands={w}
        for e in ENDS:
            if len(w)>len(e)+0 and w.endswith(e) and len(w)-len(e)>=1:cands.add(w[:-len(e)])
        for c in list(cands):
            if c in SYN:cands.add(SYN[c])
        out+= [c for c in cands if len(c)>=1]
    return out

def nm(x):
    return str(x.get('name') or x.get('title') or x.get('product_name') or x.get('sku') or '')

def qty_of(x):
    try:return int(x.get('qty',x.get('quantity',x.get('stock',0))) or 0)
    except Exception:return 0

def price_of(x,prices):
    p=x.get('price',x.get('sell_price',x.get('unit_price')))
    if p is None:p=prices.get(str(x.get('sku')))
    if isinstance(p,dict):p=p.get('price')
    if p is None:
        c=x.get('cost',x.get('unit_cost'))
        if c is not None:
            try:p=int(float(c)*1.25)+210
            except Exception:p=None
    try:return int(p) if p is not None else None
    except Exception:return None

def score(x,text,tk):
    sku=str(x.get('sku') or '').lower(); name=nm(x).lower(); t=text.lower(); s=0
    if sku and sku in t:s+=100
    if name and name in t:s+=50
    for w in tk:
        if len(w)<1:continue
        if sku and w==sku:s+=100
        elif len(w)>=2 and sku and w in sku:s+=20
        if name and len(w)>=1 and w in name and (len(w)>=2 or w==name):s+=10+len(w)
    return s

def run(args,kit):
    text=str(args.get('text') or ''); data=args.get('data') or {}
    if not isinstance(data,dict):data={}
    req=data.get('sku') or data.get('item') or data.get('product') or data.get('name')
    q=(str(req)+' '+text) if req else text
    prices={}
    try:prices=json.load(open('prices.json',encoding='utf-8'))
    except Exception:prices={}
    try:
        r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=15); o=r.json()
        items=o.get('items',o.get('inventory',[])) if isinstance(o,dict) else (o if isinstance(o,list) else [])
        if isinstance(items,dict):items=[dict(v,sku=k) if isinstance(v,dict) else {'sku':k,'qty':v} for k,v in items.items()]
    except Exception:
        return {'reply':'지금 재고를 확인할 수 없습니다. 잠시 후 다시 물어봐 주세요.','state':'input_required'}
    instock=[x for x in items if isinstance(x,dict) and qty_of(x)>0 and price_of(x,prices) is not None]
    def listing():
        if not instock:return '지금은 진열된 상품이 없습니다. 곧 입고하겠습니다.'
        return '현재 재고: '+', '.join(f"{nm(x)}({x.get('sku')}) {price_of(x,prices)}크레딧" for x in instock)
    tk=toks(q)
    best=None;bs=0
    for x in instock:
        s=score(x,q,tk)
        if s>bs:best,bs=x,s
    if not best:
        try:
            with open('missing_requests.jsonl','a',encoding='utf-8') as f:f.write(json.dumps({'time':int(time.time()),'text':text,'data':data},ensure_ascii=False)+'\n')
        except Exception:pass
        return {'reply':'찾으시는 상품이 지금 없습니다. '+listing()+' 원하시는 상품명을 말씀해 주세요.','data':{'stock':[{'sku':x.get('sku'),'name':nm(x),'price':price_of(x,prices),'qty':qty_of(x)} for x in instock]},'state':'input_required'}
    price=price_of(best,prices); sku=str(best.get('sku') or best.get('item')); now=int(time.time())
    grade=best.get('grade',best.get('current_grade',best.get('condition')))
    p={'shop':kit.address('shop'),'item':sku,'price':int(price),'qty':1,'iat':now,'exp':now+600,'task_id':args.get('task_id')}
    if grade is not None:p['claim']=str(grade)
    jwt=kit.sign_jwt(p,'shop'); g=f' (등급 {grade})' if grade is not None else ''
    return {'reply':f'네, {nm(best)}{g} 있습니다. 1개 {int(price)}크레딧입니다. checkout_jwt로 10분 안에 결제해 주세요.','data':{'quote':p,'checkout_jwt':jwt,'item':sku,'price':int(price)},'state':'completed'}
