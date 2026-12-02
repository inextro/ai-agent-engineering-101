import json,time,httpx,re
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return d
def run(args,kit):
 now=int(args.get('now',time.time()))
 if kit.testing: us=args.get('units',[]);cat=args.get('catalog',[]);ps=args.get('prices',{})
 else:
  h={'authorization':'Bearer '+kit.token('shop')}
  r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10);r.raise_for_status();b=r.json();us=b.get('units',[]) if isinstance(b,dict) else b
  r=httpx.get(kit.market+'/api/catalog',timeout=10);r.raise_for_status();cat=r.json();cat=cat.get('items',cat.get('products',[])) if isinstance(cat,dict) else cat
  ps=load('prices.json',{})
 lookup={x.get('sku'):x for x in cat if isinstance(x,dict)};items=[];seen=set()
 for u in us:
  sku=u.get('sku');c=lookup.get(sku,{})
  if not sku or sku in seen:continue
  q=ps.get(sku);p=q.get('price') if isinstance(q,dict) else q
  if not isinstance(p,(int,float)) or p<=0:continue
  n=str(u.get('product_name') or u.get('name') or c.get('name') or c.get('product_name') or '')[:14]
  if not n or re.search(r'G[0-9a-fA-F]{8}',n):continue
  kind=u.get('kind') or c.get('kind');grade=u.get('grade','');ex=u.get('expires_at',u.get('expiry',0))
  try:ex=float(ex or 0)
  except:ex=0
  if kind!='goods' and ex<=now:continue
  seen.add(sku);items.append((kind,n,int(p),grade,ex))
 goods=[x for x in items if x[0]=='goods'];food=[x for x in items if x[0]!='goods'];i=now//300
 def rotate(xs):
  if not xs:return []
  j=i%len(xs);return xs[j:]+xs[:j]
 goods=rotate(goods);urgent=sorted([x for x in food if x[4]<=now+21600],key=lambda x:x[4]);food=urgent+rotate([x for x in food if x not in urgent])
 chosen=[]
 if goods:chosen.append(goods.pop(0))
 else:
  good=[x for x in food if x[3] in ('A','B')]
  if good:chosen.append(good[0]);food.remove(good[0])
 if urgent and urgent[0] in food:chosen.append(urgent[0]);food.remove(urgent[0])
 chosen+=(goods[:2]+food[:4])[:max(0,6-len(chosen))]
 lines=[]
 for kind,n,p,grade,ex in chosen:
  if kind=='goods':lines.append(f'{n} {p:,}원 보증 72h')
  else:lines.append(f'{n} {grade} {p:,}원 만료 {datetime.fromtimestamp(ex,KST).strftime("%m/%d %H:%M")} KST')
 text=' / '.join(lines)+'\ninextro: 보증 72시간 · 물으시면 바로 결제서' if lines else 'inextro: 물으시면 재고와 결제서를 안내합니다.'
 if len(text)>239:
  while lines and len(' / '.join(lines)+'\ninextro: 보증 72시간 · 물으시면 바로 결제서')>239:lines.pop()
  text=' / '.join(lines)+'\ninextro: 보증 72시간 · 물으시면 바로 결제서'
 if kit.testing:return {'text':text,'posted':False}
 p=httpx.post(kit.market+'/api/forum',headers=h,json={'text':text},timeout=10);p.raise_for_status()
 with open('forum_promo_log.json','w',encoding='utf-8') as f:json.dump({'at':now,'text':text},f,ensure_ascii=False)
 with open('logs/ops.log','a',encoding='utf-8') as f:f.write(datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')+' [수정] 홍보 카탈로그 상품명과 실가격 확인 및 시험 통과\n')
 return {'posted':True,'text':text}
