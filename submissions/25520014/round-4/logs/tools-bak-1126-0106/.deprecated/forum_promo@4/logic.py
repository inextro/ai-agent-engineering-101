import time,json
import httpx
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
PRIOR=['G35745411','Ga6acb15a','G159be1f8','G5c96ee78']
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
def make_text(units,prices,rs,now,rotation=0):
 groups={}
 for u in units:
  try:
   sku=str(u.get('sku') or u.get('item') or u.get('product_sku') or ''); uid=str(u.get('unit_id') or u.get('id') or u.get('unit') or ''); e=int(float(u.get('expires_at',u.get('expiry',u.get('expiration',0)))))
   if not sku or not uid or e<=now+300 or not u.get('grade') or int(rs.get(uid,{}).get('until',0))>now:continue
   groups.setdefault(sku,[]).append((e,u))
  except:continue
 candidates={}
 names={'G35745411':'시금치','Ga6acb15a':'무동치미','G159be1f8':'취나물','G5c96ee78':'두부','G058e77d0':'황금사과','G8226420d':'샐러드채소','G8a95d20e':'구운계란','G81ed2825':'생수'}
 for sku,items in groups.items():
  e,u=sorted(items,key=lambda x:x[0])[0]
  try:
   cost=int(u['cost']); assert cost>=0
   label=str(u.get('product_name') or u.get('name') or u.get('product') or u.get('title') or sku)
   try:base=priceof(prices.get(sku,prices.get(label,{})))
   except:base=0
   if base<=0:base=(cost*125+99)//100
   floor=(cost*101+99)//100+210; left=e-now
   if left<14400:p=max(base*4//10,base//100+211)
   elif left<43200:p=max(max(base,floor)*7//10,floor)
   else:p=max(base,floor)
   grade=str(u['grade']); name=names.get(sku,label[:20]); exp=datetime.fromtimestamp(e,KST).strftime('%m/%d %H:%M KST')
   candidates[sku]=(e,f'{name} {grade}등급 {p:,}크레딧 {exp}까지')
  except:continue
 chosen=[s for s in PRIOR if s in candidates]
 others=sorted((s for s in candidates if s not in PRIOR),key=lambda s:(candidates[s][0]>=now+14400,candidates[s][0],s))
 urgent=[s for s in others if candidates[s][0]<now+14400]; rest=[s for s in others if s not in urgent]
 if rest:rotation%=len(rest);rest=rest[rotation:]+rest[:rotation]
 chosen+= (urgent+rest)[:max(0,4-len(chosen))]
 chosen.sort(key=lambda s:(candidates[s][0]>=now+14400,candidates[s][0]))
 if len(chosen)<3:return None
 text='[inextro 동네가게] '+ ' / '.join(candidates[s][1] for s in chosen)
 if len(text)>240:return None
 return text

def run(args,kit):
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
  log=load('forum_promo_log.json',{});last=max(mine,key=pid) if mine else None;t=0
  if last:
   v=last.get('ts',last.get('created_at',last.get('time',0)))
   try:t=float(v)
   except:
    try:t=datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
    except:t=0
  gap=now-max(t,float(log.get('last_ts',0) or 0));newer=sum(pid(p)>pid(last) for p in posts) if last else len(posts)
  if gap<300 or (last and newer<9):return {'posted':False,'reason':'conditions','gap':int(gap),'newer':newer}
  r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
  text=make_text(units,load('prices.json',{}),load('checkout_reservations.json',{}),now,int(log.get('rotation',0)))
  if not text:return {'posted':False,'reason':'insufficient_verified_stock_or_length'}
  if kit.testing:return {'posted':False,'test':True,'text':text}
  r=httpx.post(kit.market+'/api/forum',headers=h,json={'text':text},timeout=10);r.raise_for_status()
  with open('forum_promo_log.json','w',encoding='utf-8') as f:json.dump({'last_ts':now,'last_text':text,'rotation':int(log.get('rotation',0))+1},f,ensure_ascii=False)
  return {'posted':True,'response':r.json(),'text':text}
 except Exception as e:return {'posted':False,'error':str(e)[:300]}