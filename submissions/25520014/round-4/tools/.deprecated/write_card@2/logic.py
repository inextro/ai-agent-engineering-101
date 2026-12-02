import json,time,collections
import httpx

def build(units,top,now):
    live=[]
    for u in units:
        try:
            e=int(float(u.get('expires_at',u.get('expiry',0))))
            if e>now+300 and u.get('sku'):live.append(u)
        except Exception:continue
    names={}
    cnt=collections.Counter()
    for u in live:
        s=u['sku'];cnt[s]+=1
        names.setdefault(s,str(u.get('product_name') or u.get('name') or s)[:12])
    order=[s for s in top if s in names]
    order+=[s for s,_ in sorted(cnt.items(),key=lambda kv:(-kv[1],kv[0])) if s not in order]
    shown='·'.join(names[s] for s in order[:3])
    return '진열 '+str(len(live))+'개 · '+shown+' · 여러 품목 한 번에 말씀하시면 품목마다 결제서'

def run(args, kit):
    desc=args.get('description')
    if not desc:
        if kit.testing and 'units' in args:
            desc=build(args['units'],args.get('top',[]),args.get('now',int(time.time())))
        else:
            now=int(time.time())
            h={'authorization':'Bearer '+kit.token('shop')}
            b=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10).json()
            units=b.get('units',[]) if isinstance(b,dict) else b
            top=[]
            try:
                cat=httpx.get(kit.market+'/api/catalog',timeout=10).json()
                food={x['sku'] for x in cat if x.get('kind')=='food'}
                c=collections.Counter()
                with open('demand_history.json',encoding='utf-8') as f:ents=json.load(f).get('entries',[])
                for e in ents:
                    d=e.get('data') or {};s=d.get('sku') or d.get('item')
                    if e.get('kind')=='settle' and s in food and float(e.get('ts',0))>=now-21600:c[s]+=1
                top=[s for s,_ in sorted(c.items(),key=lambda kv:(-kv[1],kv[0]))[:10]]
            except Exception:top=[]
            desc=build(units,top,now)
    card={'name':kit.name,'description':desc,'url':kit.shop_url,'version':'1.0.0','capabilities':{},
          'defaultInputModes':['text/plain','application/json'],'defaultOutputModes':['text/plain','application/json'],
          'skills':[{'id':'checkout','name':'상품 견적과 결제','description':'상품명 또는 SKU로 문의하면 재고·가격과 checkout_jwt를 첫 답에 함께 드립니다.','tags':['shop','food','checkout']}]}
    if kit.testing and 'units' in args:
        return {'ok':True,'card':card}
    with open('card.json','w',encoding='utf-8') as f:json.dump(card,f,ensure_ascii=False)
    with open('card.json',encoding='utf-8') as f:back=json.load(f)
    return {'ok':isinstance(back.get('capabilities'),dict),'card':back}
