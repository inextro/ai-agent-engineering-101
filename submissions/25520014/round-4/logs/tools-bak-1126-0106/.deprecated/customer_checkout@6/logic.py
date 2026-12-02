import json, os
from datetime import datetime, timezone, timedelta
import httpx

def run(args, kit):
    text = args.get('text','').strip()
    headers={'authorization':'Bearer '+kit.token('shop')}
    r=httpx.get(kit.market+'/api/inventory',headers=headers,timeout=15)
    if r.status_code >= 400:
        return {'reply':'재고를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
    body=r.json()
    units=body.get('units',[]) if isinstance(body,dict) else []
    groups={}
    for u in units:
        sku=u.get('sku')
        if sku: groups.setdefault(sku,[]).append(u)
    prices={}
    try:
        with open('prices.json',encoding='utf-8') as f: prices=json.load(f)
    except Exception: pass
    def price(sku, arr):
        p=prices.get(sku)
        if isinstance(p,dict): p=p.get('price') or p.get('sale_price')
        if p is not None:
            return int(p)
        c=arr[0].get('cost',0)
        return int(float(c)*1.25+210)
    def expiry(u):
        x=u.get('expires_at')
        try: return datetime.fromisoformat(str(x).replace('Z','+00:00'))
        except Exception: return datetime.max.replace(tzinfo=timezone.utc)
    for arr in groups.values(): arr.sort(key=expiry)
    matches=[]
    q=text.lower()
    for sku,arr in groups.items():
        u=arr[0]
        hay=(str(sku)+' '+str(u.get('name',''))).lower()
        if q and any(tok in hay for tok in q.replace('?',' ').split() if len(tok)>=1): matches.append((sku,arr))
    if not matches:
        if not groups:
            reply='현재 진열된 상품이 없습니다.'
        else:
            rows=[]
            for sku,arr in groups.items(): rows.append(f"{arr[0].get('name',sku)} {len(arr)}개, {price(sku,arr)}크레딧")
            reply='찾으시는 상품은 없지만 현재 재고는 다음과 같습니다: '+'; '.join(rows)
        return {'reply':reply,'state':'input_required'}
    sku,arr=matches[0]; u=arr[0]; p=price(sku,arr); grade=u.get('grade','')
    exp=u.get('expires_at','')
    try:
        dt=expiry(u).astimezone(timezone(timedelta(hours=9)))
        expkr=dt.strftime('%Y-%m-%d %H:%M KST')
        hours=(dt-datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=9)))).total_seconds()/3600
    except Exception: expkr=str(exp); hours=999
    warnings=[]
    if grade=='C': warnings.append('C등급')
    if hours<=12: warnings.append('유통기한 12시간 이내')
    claim={'item':sku,'price':int(p),'grade':grade}
    jwt=kit.sign_jwt(claim,'shop')
    note=(' ('+', '.join(warnings)+')') if warnings else ''
    reply=f"{u.get('name',sku)} {p}크레딧, {grade}등급, 유통기한 {expkr}{note}입니다. checkout_jwt: {jwt}"
    return {'reply':reply,'data':{'checkout_jwt':jwt,'item':sku,'price':int(p)},'state':'completed'}
