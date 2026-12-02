import json, os, time, uuid
from datetime import datetime, timezone, timedelta
import httpx

KST=timezone(timedelta(hours=9))

def load(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f: return json.load(f)
    except Exception: return default

def run(args, kit):
    text=args.get('text','')
    task=args.get('task_id') or ('checkout-'+uuid.uuid4().hex)
    headers={'authorization':'Bearer '+kit.token('shop')}
    r=httpx.get(kit.market+'/api/inventory',headers=headers,timeout=20)
    if r.status_code != 200:
        return {'reply':'재고를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
    body=r.json()
    units=body.get('units', body if isinstance(body,list) else [])
    prices=load('prices.json',{})
    reservations=load('checkout_reservations.json',{})
    now=int(time.time())
    reservations={k:v for k,v in reservations.items() if int(v.get('until',0))>now}
    reserved=set(reservations)
    def val(u,*keys):
        for k in keys:
            if u.get(k) is not None: return u[k]
        return ''
    def label(u):
        return str(val(u,'product_name','name','product','title','sku'))
    q=text.lower()
    matches=[]
    for u in units:
        uid=str(val(u,'unit_id','id','unit'))
        if uid in reserved: continue
        sku=str(val(u,'sku','item','product_sku'))
        name=label(u)
        if q and (q in name.lower() or q in sku.lower()): matches.append(u)
    def exp(u):
        try: return int(val(u,'expires_at','expiry','expiration'))
        except: return 9223372036854775807
    matches.sort(key=exp)
    if not matches:
        available=[]
        for u in units:
            uid=str(val(u,'unit_id','id','unit'))
            if uid in reserved: continue
            sku=str(val(u,'sku','item','product_sku'))
            p=prices.get(sku, prices.get(label(u),{}))
            price=p.get('price') if isinstance(p,dict) else p
            available.append(f'{label(u)} {price}크레딧')
        msg='현재 재고가 없습니다.' if not available else '현재 재고: '+', '.join(available)
        return {'reply':msg,'state':'input_required'}
    u=matches[0]
    uid=str(val(u,'unit_id','id','unit')); sku=str(val(u,'sku','item','product_sku'))
    p=prices.get(sku, prices.get(label(u),{}))
    price=int(p.get('price',p) if isinstance(p,dict) else p)
    grade=str(val(u,'grade','claim','quality'))
    expires=exp(u)
    payload={'id':str(uuid.uuid4()),'shop':kit.name,'shop_url':kit.shop_url,'item':sku,'price':price,'task':task,'currency':'credits','iat':now,'unit':uid,'cert':val(u,'cert'),'claim':grade}
    jwt=kit.sign_jwt(payload,'shop')
    reservations[uid]={'until':now+600,'sku':sku,'task':task}
    with open('checkout_reservations.json','w',encoding='utf-8') as f: json.dump(reservations,f,ensure_ascii=False)
    exptext=datetime.fromtimestamp(expires,KST).strftime('%Y-%m-%d %H:%M') if expires<9223372036854775807 else '미상'
    reply=f'{label(u)} · {price}크레딧 · {grade} · {exptext} KST'
    return {'reply':reply,'data':{'checkout_jwt':jwt},'state':'completed'}
