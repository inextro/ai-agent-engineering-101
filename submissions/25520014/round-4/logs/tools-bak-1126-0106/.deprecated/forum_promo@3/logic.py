import time,json
import httpx
from datetime import datetime,timezone,timedelta

def format_expiry(e):
 return datetime.fromtimestamp(e,timezone(timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST')

def run(args,kit):
 h={'authorization':'Bearer '+kit.token('shop')}; now=int(time.time())
 try:
  r=httpx.get(kit.market+'/api/forum',params={'limit':100},headers=h,timeout=10);r.raise_for_status(); b=r.json()
  posts=b if isinstance(b,list) else next((b[k] for k in ('posts','items','data','forum') if isinstance(b.get(k),list)),[])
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
  try:
   with open('forum_promo_log.json',encoding='utf-8') as f:log=json.load(f)
  except:log={}
  last=max(mine,key=pid) if mine else None
  t=0
  if last:
   v=last.get('ts',last.get('created_at',last.get('time',0)))
   try:t=float(v)
   except:
    try:t=datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
    except:t=0
  gap=now-max(t,float(log.get('last_ts',0) or 0)); newer=sum(pid(p)>pid(last) for p in posts) if last else len(posts)
  if gap<300 or (last and newer<9):return {'posted':False,'reason':'conditions','gap':int(gap),'newer':newer}
  r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10);r.raise_for_status(); b=r.json(); units=b.get('units',[]) if isinstance(b,dict) else b
  valid=[]
  for u in units:
   try:e=int(float(u.get('expires_at',u.get('expiry',0))))
   except:continue
   if e>now+300 and u.get('grade') and u.get('sku'):valid.append((e,u))
  if not valid:return {'posted':False,'reason':'no_verified_stock'}
  valid.sort(key=lambda x:x[0]);e,u=valid[0]; name=str(u.get('product_name') or u.get('name') or u['sku'])[:35]; grade=str(u['grade']); exp=format_expiry(e)
  text=f'[inextro 동네가게] {name} {grade}등급, 유통기한 {exp}까지. 가격과 재고는 문의해 주세요. 단위마다 등급과 기한이 다를 수 있습니다.'
  if kit.testing:return {'posted':False,'test':True,'text':text}
  r=httpx.post(kit.market+'/api/forum',headers=h,json={'text':text},timeout=10);r.raise_for_status()
  with open('forum_promo_log.json','w',encoding='utf-8') as f:json.dump({'last_ts':now,'last_text':text,'last_lead':u['sku']},f,ensure_ascii=False)
  return {'posted':True,'response':r.json(),'text':text}
 except Exception as e:return {'posted':False,'error':str(e)[:300]}
