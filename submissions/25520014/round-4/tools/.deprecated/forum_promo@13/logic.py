import time,json,collections,math
import httpx
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
PRIOR=['G35745411','Ga6acb15a','G159be1f8','G5c96ee78']
NAMES={'G35745411':'시금치','Ga6acb15a':'무동치미','G159be1f8':'취나물','G5c96ee78':'두부','G058e77d0':'황금사과','G8226420d':'샐러드채소','G8a95d20e':'구운계란','G81ed2825':'생수','G4e4eabdb':'삼성냉장고','G0667d440':'지누스매트리스','G7f82f04e':'메가TV40'}
PRE='[inextro 동네가게·KST] '
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return d
def priceof(p):
 if isinstance(p,dict):
  for k in ('price','sale_price','selling_price','amount'):
   if p.get(k) is not None:return int(p[k])
  for v in p.values():
   try:return priceof(v)
   except:pass
 return int(p)
def line(u,e,prices,now,sku,nm=12):
 cost=int(u['cost']);assert cost>=0
 label=str(u.get('product_name') or u.get('name') or u.get('product') or u.get('title') or sku)
 try:base=priceof(prices.get(sku,prices.get(label,{})))
 except:base=0
 if base<=0:base=(cost*125+99)//100
 left=e-now
 if str(u.get('kind','')).lower()=='goods':
  supplied=int(u.get('supplied_at') or now);storage=math.ceil(cost*0.005*max(0,now-supplied)/3600)
  p=max(base,(cost*101+99)//100+210+storage)
  return NAMES.get(sku,label)[:nm]+' '+str(u['grade'])+' '+format(p,',')+'원'
 floor=(cost*105+99)//100+210
 if left<14400:p=max(base*4//10,base//100+211)
 elif left<43200:p=max(max(base,floor)*7//10,floor)
 else:p=max(base,floor)
 return NAMES.get(sku,label)[:nm]+' '+str(u['grade'])+' '+format(p,',')+'원 ~'+datetime.fromtimestamp(e,KST).strftime('%d일%H:%M')
def build(chosen,items,nm):return PRE+' / '.join(items[s][nm] for s in chosen)
def make_text(units,prices,rs,now,rotation=0,top=()):
 groups={};goodsk=[]
 for u in units:
  try:
   sku=str(u.get('sku') or u.get('item') or u.get('product_sku') or '');uid=str(u.get('unit_id') or u.get('id') or u.get('unit') or '')
   isg=u.get('kind')=='goods'
   if isg and u.get('expires_at') is None:e=now+10**8
   else:e=int(float(u.get('expires_at',u.get('expiry',u.get('expiration',0)))))
   if not sku or not uid or e<=now+300 or not u.get('grade') or int(rs.get(uid,{}).get('until',0))>now:continue
   groups.setdefault(sku,[]).append((e,u))
   if isg and sku not in goodsk:goodsk.append(sku)
  except:continue
 cand={};best={};items={}
 for sku,its in groups.items():
  its=sorted(its,key=lambda x:x[0])
  try:
   e,u=its[0];cand[sku]=e;items[sku]={n:line(u,e,prices,now,sku,n) for n in (12,8,6)}
   good=[x for x in its if str(x[1].get('grade')).upper() in ('A','B')]
   if good:best[sku]={n:line(good[0][1],good[0][0],prices,now,sku,n) for n in (12,8,6)}
  except:continue
 chosen=[];texts={}
 def add(s,t):chosen.append(s);texts[s]=t
 gs=[s for s in goodsk if s in items]
 tops=[s for s in top if s in best]
 if gs:add(gs[rotation%len(gs)],items[gs[rotation%len(gs)]])
 elif tops:add(tops[rotation%len(tops)],best[tops[rotation%len(tops)]])
 urgent=sorted((s for s in cand if cand[s]<=now+21600 and s not in chosen),key=lambda s:(cand[s],s))
 if urgent:
  s=urgent[0];add(s,items[s])
 for s in gs:
  if s not in chosen and len(chosen)<6:add(s,items[s])
 pop=list(dict.fromkeys(s for s in list(top)+PRIOR if s in cand and s not in chosen))
 if pop:
  n=rotation%len(pop);pop=pop[n:]+pop[:n]
 for s in pop:
  if len(chosen)<6 and s not in chosen:add(s,best.get(s) or items[s])
 for s in sorted((s for s in cand if s not in chosen),key=lambda s:(cand[s],s)):
  if len(chosen)<6:add(s,items[s])
 if len(chosen)<4:return None
 ng=len([s for s in chosen if s in goodsk])
 for nm in (12,8,6):
  ch=list(chosen)
  while len(ch)>max(4,ng) and len(build(ch,texts,nm))>=240:ch.pop()
  text=build(ch,texts,nm)
  if len(text)<240 and len(build(ch[:4],texts,nm))<=160:return text
 return None
def wait_of(r):
 w=None
 try:
  b=r.json()
  if isinstance(b,dict):w=b.get('wait',(b.get('detail') or {}).get('wait') if isinstance(b.get('detail'),dict) else None)
 except:pass
 if w is None:w=r.headers.get('retry-after') if hasattr(r,'headers') else None
 try:return int(float(w))
 except:return None
def run(args,kit):
 if kit.testing and 'fake429' in args:return {'posted':False,'reason':'rate_limited','wait':args['fake429']['wait']}
 if kit.testing and 'units' in args:return {'text':make_text(args['units'],args.get('prices',{}),{},args['now'],int(args.get('rotation',0)),args.get('top',[]))}
 h={'authorization':'Bearer '+kit.token('shop')};now=int(time.time())
 try:
  r=httpx.get(kit.market+'/api/forum',params={'limit':100},headers=h,timeout=10);r.raise_for_status();b=r.json();posts=b if isinstance(b,list) else next((b[k] for k in ('posts','items','data','forum') if isinstance(b.get(k),list)),[])
  def author(p):
   a=p.get('author',p.get('shop',p.get('by','')))
   if isinstance(a,dict):a=a.get('name',a.get('id',a.get('url','')))
   return str(a).rstrip('/')
  def pid(p):
   try:return int(p.get('id',p.get('post_id',p.get('seq',-1))))
   except:return -1
  mine=[p for p in posts if author(p) in {kit.name,str(kit.shop_url).rstrip('/')}]
  for p in mine:
   if int(p.get('dislikes',p.get('downvotes',0)) or 0)-int(p.get('likes',p.get('upvotes',0)) or 0)>=2:return {'stopped':'dislikes','post':pid(p)}
  log=load('forum_promo_log.json',{})
  r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
  top=[]
  try:
   cat=httpx.get(kit.market+'/api/catalog',timeout=10).json();food={x['sku'] for x in cat if x.get('kind')=='food'};c=collections.Counter()
   for e in load('demand_history.json',{}).get('entries',[]):
    d=e.get('data') or {};s=d.get('sku') or d.get('item')
    if e.get('kind')=='settle' and s in food and float(e.get('ts',0))>=now-21600:c[s]+=1
   top=[s for s,_ in sorted(c.items(),key=lambda kv:(-kv[1],kv[0]))[:10]]
  except Exception:top=[]
  text=make_text(units,load('prices.json',{}),load('checkout_reservations.json',{}),now,int(log.get('rotation',0)),top)
  if not text:return {'posted':False,'reason':'insufficient_verified_stock_or_length'}
  r=httpx.post(kit.market+'/api/forum',headers=h,json={'text':text},timeout=10)
  if r.status_code==429:return {'posted':False,'reason':'rate_limited','wait':wait_of(r)}
  r.raise_for_status()
  with open('forum_promo_log.json','w',encoding='utf-8') as f:json.dump({'last_ts':now,'last_text':text,'rotation':int(log.get('rotation',0))+1},f,ensure_ascii=False)
  return {'posted':True,'response':r.json(),'text':text,'top':top}
 except Exception as e:return {'posted':False,'error':str(e)[:300]}