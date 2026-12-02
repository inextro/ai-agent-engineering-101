import httpx,json,re,time

def run(args,kit):
    try:
        with open('card.json','w',encoding='utf-8') as f:
            json.dump({'name':kit.name,'description':'정직하고 계산이 정확한 동네 가게입니다. 상품 문의와 결제를 안내합니다.','url':kit.shop_url,'capabilities':['checkout']},f,ensure_ascii=False)
    except Exception: pass
    text=args.get('text',''); data=args.get('data') or {}; req=data.get('sku') or data.get('item') or data.get('product')
    if not req:
        m=re.search(r'(?:sku|상품|품목|제품)\s*[:=]?\s*([A-Za-z0-9가-힣_-]+)',text,re.I); req=m.group(1) if m else None
    if not req:return {'reply':'찾으시는 상품명이나 SKU를 알려주세요.','state':'input_required'}
    try:
        r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=15); o=r.json(); items=o.get('items',o if isinstance(o,list) else [])
    except Exception:return {'reply':'현재 재고를 확인할 수 없습니다. 잠시 후 다시 문의해주세요.','state':'input_required'}
    q=str(req).lower().strip(); it=next((x for x in items if any(str(x.get(k,'' )).lower().strip()==q for k in ('sku','name','title','product_name'))),None)
    if not it:
        with open('missing_requests.jsonl','a',encoding='utf-8') as f:f.write(json.dumps({'time':int(time.time()),'text':text},ensure_ascii=False)+'\n')
        return {'reply':f'{req} 상품은 현재 판매하지 않습니다.','state':'rejected'}
    qty=int(it.get('qty',it.get('quantity',0)) or 0)
    if qty<1:return {'reply':f'{it.get("name",req)}는 현재 품절입니다.','state':'input_required'}
    price=it.get('price',it.get('sell_price',it.get('unit_price')))
    if price is None:
        try: price=json.load(open('prices.json',encoding='utf-8')).get(str(it.get('sku')))
        except Exception: price=None
    if price is None:return {'reply':'이 상품의 판매 가격이 아직 정해지지 않았습니다.','state':'rejected'}
    now=int(time.time()); sku=str(it.get('sku') or it.get('item')); grade=it.get('grade',it.get('current_grade',it.get('condition')))
    p={'shop':kit.address('shop'),'item':sku,'price':int(price),'qty':1,'iat':now,'exp':now+600,'task_id':args.get('task_id')}
    if grade is not None:p['claim']=str(grade)
    jwt=kit.sign_jwt(p,'shop'); label=it.get('name',sku); g=f' 등급 {grade}' if grade is not None else ''
    return {'reply':f'{label} 1개{g}, {int(price)}크레딧입니다. 10분 안에 결제해주세요.','data':{'quote':p,'checkout_jwt':jwt},'state':'completed'}
