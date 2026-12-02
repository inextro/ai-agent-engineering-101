import httpx, json, re, time

def _missing(args):
    try:
        with open('missing_requests.jsonl','a',encoding='utf-8') as f: pass
    except Exception: pass
    try:
        with open('missing_requests.jsonl','a',encoding='utf-8') as f:
            f.write(json.dumps({'time':int(time.time()),'text':args.get('text',''),'data':args.get('data') or {}},ensure_ascii=False)+'\n')
    except Exception: pass

def run(args, kit):
    text=args.get('text',''); data=args.get('data') or {}
    requested=data.get('sku') or data.get('item') or data.get('product')
    if not requested:
        m=re.search(r'(?:sku|상품|품목|제품)\s*[:=]?\s*([A-Za-z0-9가-힣_-]+)',text,re.I)
        if m: requested=m.group(1)
    if not requested:
        return {'reply':'찾으시는 상품명이나 SKU를 알려주세요.','state':'input_required'}
    try:
        r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=15)
        obj=r.json(); items=obj.get('items',obj if isinstance(obj,list) else [])
    except Exception:
        return {'reply':'현재 재고를 확인할 수 없습니다. 잠시 후 다시 문의해주세요.','state':'input_required'}
    q=str(requested).strip().lower(); item=None
    for x in items:
        if any(v is not None and str(v).strip().lower()==q for v in [x.get('sku'),x.get('name'),x.get('title'),x.get('product_name')]):
            item=x; break
    if item is None:
        _missing(args); return {'reply':f'{requested} 상품은 현재 판매하지 않습니다.','state':'rejected'}
    sku=str(item.get('sku') or item.get('item')); qty=int(item.get('qty',item.get('quantity',0)) or 0)
    if qty<1:
        _missing(args); return {'reply':f'{item.get("name",sku)}는 현재 품절입니다.','state':'input_required'}
    price=item.get('price',item.get('sell_price',item.get('unit_price')))
    if price is None:
        try:
            with open('prices.json',encoding='utf-8') as f: price=json.load(f).get(sku)
        except Exception: price=None
    if price is None: return {'reply':'이 상품의 판매 가격이 아직 정해지지 않았습니다.','state':'rejected'}
    price=int(price); grade=item.get('grade',item.get('current_grade',item.get('condition'))); now=int(time.time())
    payload={'shop':kit.address('shop'),'item':sku,'price':price,'qty':1,'iat':now,'exp':now+600,'task_id':args.get('task_id')}
    if grade is not None: payload['claim']=str(grade)
    jwt=kit.sign_jwt(payload,'shop'); label=item.get('name',sku)
    claim=f' 등급 {grade}' if grade is not None else ''
    return {'reply':f'{label} 1개{claim}, {price}크레딧입니다. 10분 안에 결제해주세요.','data':{'quote':payload,'checkout_jwt':jwt},'state':'completed'}
