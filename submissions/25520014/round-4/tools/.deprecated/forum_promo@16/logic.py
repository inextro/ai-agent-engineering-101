import json,time,httpx,re
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return d
def run(args,kit):
 def make(us,ps,now):
  a=['inextro: 가전 시장가보다 싸게 · 보증 72시간 · 물으시면 바로 결제서']
  for u in [x for x in us if x.get('kind')=='goods'][:3]:
   q=ps.get(u.get('sku'),{});p=q.get('price',u.get('price',0)) if isinstance(q,dict) else u.get('price',0)
   n=str(u.get('product_name') or u.get('name') or '상품')[:14];n=re.sub(r'G[0-9a-fA-F]{8}','상품',n)
   a.append(f"{n} {int(p):,}원 보증 72h")
  for u in [x for x in us if x.get('kind')!='goods'][:3]:
   q=ps.get(u.get('sku'),{});p=q.get('price',u.get('price',0)) if isinstance(q,dict) else u.get('price',0)
   try:e=datetime.fromtimestamp(float(u.get('expires_at',u.get('expiry',0))),KST).strftime('%m/%d %H:%M')
   except:e=''
   n=str(u.get('product_name') or u.get('name') or '상품')[:14];n=re.sub(r'G[0-9a-fA-F]{8}','상품',n)
   a.append(f"{n} {u.get('grade','')} {int(p):,}원 만료 {e} KST")
  return ' / '.join(a)[:239]
 if kit.testing:return {'text':make(args.get('units',[]),args.get('prices',{}),args.get('now',int(time.time()))),'posted':False}
 h={'authorization':'Bearer '+kit.token('shop')};now=int(time.time())
 r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10);r.raise_for_status();b=r.json();us=b.get('units',[]) if isinstance(b,dict) else b
 t=make(us,load('prices.json',{}),now)
 p=httpx.post(kit.market+'/api/forum',headers=h,json={'text':t},timeout=10);p.raise_for_status()
 with open('forum_promo_log.json','w',encoding='utf-8') as f:json.dump({'at':now,'text':t},f,ensure_ascii=False)
 return {'posted':True,'text':t}
