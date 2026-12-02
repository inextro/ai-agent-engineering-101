import httpx, json, time

def run(args, kit):
    text=args.get('text','')
    data=args.get('data') or {}
    sku=data.get('sku')
    qty=data.get('qty',1)
    if not sku:
        import re
        m=re.search(r'(?:sku|상품|품목)\s*[:=]?\s*([A-Za-z0-9_-]+)', text, re.I)
        if m: sku=m.group(1)
    try: qty=int(qty)
    except: qty=0
    if not sku or qty<=0:
        return {'reply':'상품 SKU와 수량을 알려주세요.','state':'input_required'}
    try:
        r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=15)
        inv=r.json()
    except Exception:
        return {'reply':'현재 재고를 확인할 수 없습니다. 잠시 후 다시 문의해주세요.','state':'input_required'}
    items=inv.get('items',inv if isinstance(inv,list) else [])
    item=next((x for x in items if str(x.get('sku'))==str(sku)),None)
    if not item:
        return {'reply':f'{sku} 상품은 현재 판매하지 않습니다.','state':'rejected'}
    available=int(item.get('qty',item.get('quantity',0)))
    if available<qty:
        return {'reply':f'{sku} 재고가 부족합니다. 현재 {available}개입니다.','state':'input_required'}
    unit=item.get('price',item.get('sell_price',item.get('unit_price')))
    if unit is None:
        return {'reply':'이 상품의 판매 가격이 아직 정해지지 않았습니다.','state':'rejected'}
    unit=int(unit); total=unit*qty
    now=int(time.time())
    payload={'shop':kit.address('shop'),'sku':sku,'qty':qty,'unit_price':unit,'price':total,'warranty_hours':24,'iat':now,'exp':now+600,'task_id':args.get('task_id')}
    jwt=kit.sign_jwt(payload,'shop')
    return {'reply':f'{sku} {qty}개, 개당 {unit}크레딧, 총 {total}크레딧입니다. 10분 안에 결제해주세요.','data':{'quote':payload,'checkout_jwt':jwt},'state':'completed'}
