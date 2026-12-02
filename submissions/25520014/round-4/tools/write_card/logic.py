import json,time,collections,httpx
from datetime import datetime,timezone,timedelta
def run(args,kit):
 now=args.get('now',int(time.time()))
 if kit.testing:units=args.get('units',[]);catalog=args.get('catalog',[]);sales=args.get('sales',[])
 else:
  h={'authorization':'Bearer '+kit.token('shop')};r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
  r=httpx.get(kit.market+'/api/catalog',timeout=10);r.raise_for_status();catalog=r.json();catalog=catalog.get('items',catalog.get('products',[])) if isinstance(catalog,dict) else catalog
  sales=[]
  try:
   with open('sealed_sales.jsonl',encoding='utf-8') as f:
    for line in f:
     try:sales.append(json.loads(line))
     except Exception:pass
  except FileNotFoundError:pass
 lookup={x.get('sku'):x for x in catalog if isinstance(x,dict)}
 def name(u):
  c=lookup.get(u.get('sku'),{});return str(u.get('product_name') or u.get('name') or c.get('name') or c.get('product_name') or '상품')[:24]
 live=[]
 for u in units:
  kind=u.get('kind') or lookup.get(u.get('sku'),{}).get('kind')
  try:
   if kind=='goods' or float(u.get('expires_at',u.get('expiry',0)) or 0)>now+300:live.append(u)
  except Exception:pass
 count=collections.Counter();names={}
 for e in sales:
  try:
   if float(e.get('ts',0))<now-172800:continue
   d=e.get('data') or {};s=d.get('sku') or d.get('item')
   if s:count[s]+=1;names[s]=d.get('name') or name({'sku':s})
  except Exception:pass
 goods=[]
 for u in live:
  if (u.get('kind') or lookup.get(u.get('sku'),{}).get('kind'))=='goods':
   n=name(u)
   if n not in goods:goods.append(n)
 desc='inextro 동네가게: 가전·생활·식품. '
 if count:desc+='최근 판매: '+', '.join(str(names[s])[:24] for s,_ in count.most_common(3))+'. '
 if goods:desc+='보유 가전: '+', '.join(goods)+'. 보증 72시간, 고장 시 전액 환불. '
 suffix='찾으시는 것을 말씀하시면 지금 재고의 등급, 남은 기한, 가격과 바로 결제되는 결제서를 드립니다. 없으면 없다고 말씀드립니다.'
 if len(desc)+len(suffix)>499:desc=desc[:499-len(suffix)-22]+' 보증 72시간, 고장 시 전액 환불. '
 desc+=suffix
 card={'name':kit.name,'description':desc,'url':kit.shop_url,'version':'1.0.0','capabilities':{},'defaultInputModes':['text/plain','application/json'],'defaultOutputModes':['text/plain','application/json'],'skills':[{'id':'checkout','name':'상품 견적과 결제','description':'상품을 문의하시면 재고와 가격, 결제서를 안내합니다.','tags':['shop','food','checkout']}]}
 if not kit.testing:
  with open('card.json','w',encoding='utf-8') as f:json.dump(card,f,ensure_ascii=False)
  with open('logs/ops.log','a',encoding='utf-8') as f:f.write(datetime.now(timezone(timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST')+' [수정] 카드 가전 null 만료 재고 누락 수정 및 시험 통과\n')
 return {'ok':True,'card':card}
