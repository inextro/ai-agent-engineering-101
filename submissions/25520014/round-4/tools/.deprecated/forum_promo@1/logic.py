import json,time,math
from datetime import datetime
import httpx
MAXEXP=9223372036854775807
END_TS=1795596900
LOG='forum_promo_log.json'
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return d
def field(u,*ks):
 for k in ks:
  if isinstance(u,dict) and u.get(k) is not None:return u[k]
 return ''
def label(u):return str(field(u,'product_name','name','product','title','sku'))
def skuof(u):return str(field(u,'sku','item','product_sku'))
def expof(u):
 try:return int(float(field(u,'expires_at','expiry','expiration')))
 except:return MAXEXP
def priceof(p):
 if isinstance(p,dict):
  for k in ('price','sale_price','selling_price','amount'):
   if p.get(k) is not None:return int(p[k])
  for v in p.values():
   try:return priceof(v)
   except:pass
 return int(p)
def floor_price(cost):return int(math.ceil(cost*1.01))+210
def unit_price(u,base,now):
 try:cost=int(field(u,'cost') or 0)
 except:cost=0
 fl=floor_price(cost)
 if not base or base<=0:base=int(math.ceil(cost*1.25))
 base=max(int(base),fl)
 left=expof(u)-now
 if left<4*3600:return fl,True
 if left<12*3600:return max(int(base*0.7),fl),True
 return base,False
def offers(units,prices,now):
 best={}
 for u in units:
  e=expof(u)
  if e<=now+300:continue
  s=skuof(u) or label(u)
  if s not in best or e<expof(best[s]):best[s]=u
 out=[]
 for s,u in best.items():
  try:base=priceof(prices.get(skuof(u),prices.get(label(u),{})))
  except:base=0
  p,disc=unit_price(u,base,now);e=expof(u)
  out.append({'sku':s,'name':label(u)[:20],'grade':str(field(u,'grade','claim','quality')),'price':p,'disc':disc,'exp':e,'hours':(None if e>=MAXEXP else int((e-now)//3600))})
 out.sort(key=lambda o:(0 if o['disc'] else 1,o['exp'],o['sku']))
 return out
def build_body(units,prices,now,log):
 os_=offers(units,prices,now)
 if not os_:return None,None
 last=log.get('last_lead')
 skus=[o['sku'] for o in os_]
 i=(skus.index(last)+1)%len(os_) if last in skus else 0
 lead=os_[i];rest=[os_[(i+k)%len(os_)] for k in range(1,len(os_))][:2]
 g=(' '+lead['grade']+'등급') if lead['grade'] else ''
 h=('기한 '+(str(lead['hours'])+'시간 남음' if lead['hours'] is not None else '미상'))
 if lead['hours']==0:h='기한 1시간 미만 남음'
 head='[inextro 동네가게] '+lead['name']+g+' '+str(lead['price'])+'크레딧, '+h+(' 할인' if lead['disc'] else '')
 tail=' · 상품명으로 물어보시면 결제서를 첫 답에 드립니다.'
 for n in (2,1,0):
  mid=(' · 그 밖에 '+', '.join(o['name']+' '+str(o['price'])+'크레딧' for o in rest[:n])) if n and rest[:n] else ''
  t=head+mid+tail
  if len(t)<=240:return t,lead['sku']
 return None,None
def posts_of(b):
 if isinstance(b,list):return b
 if isinstance(b,dict):
  for k in ('posts','items','data','forum'):
   if isinstance(b.get(k),list):return b[k]
 return []
def pid(p):
 try:return int(field(p,'id','post_id','seq'))
 except:return -1
def pts(p):
 v=field(p,'ts','created_at','time','at')
 try:return float(v)
 except:pass
 try:return datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
 except:return 0.0
def num(p,*ks):
 try:return int(field(p,*ks) or 0)
 except:return 0
def ours(p,names):
 a=field(p,'author','shop','by','from')
 if isinstance(a,dict):a=field(a,'name','id','url','shop_url')
 a=str(a).rstrip('/')
 return a in names
def check(posts,names,now,log_ts=0):
 mine=[p for p in posts if ours(p,names)]
 for p in mine:
  if num(p,'dislikes','down','downvotes')-num(p,'likes','up','upvotes')>=2:return {'stop':'dislikes','post':pid(p)}
 if not mine:
  gap=now-log_ts if log_ts else 10**9
  return {'ok':gap>=300,'newer':len(posts),'gap':gap,'last':None}
 last=max(mine,key=pid);lid=pid(last)
 newer=sum(1 for p in posts if pid(p)>lid)
 gap=now-max(pts(last),float(log_ts or 0))
 return {'ok':newer>=9 and gap>=300,'newer':newer,'gap':int(gap),'last':lid}
def run(args,kit):
 end_ts=int(args.get('end_ts') or END_TS);now=int(time.time())
 if now>=end_ts:return {'stopped':'time','now':now,'end_ts':end_ts}
 H={'authorization':'Bearer '+kit.token('shop')}
 names={'inextro',str(kit.name),str(kit.shop_url).rstrip('/')}
 log=load(LOG,{})
 try:
  r=httpx.get(kit.market+'/api/inventory',headers=H,timeout=20);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
 except Exception as e:return {'posted':False,'error':'inventory '+str(e)[:200]}
 prices=load('prices.json',{})
 deadline=time.time()+150;c={}
 while True:
  now=int(time.time())
  if now>=end_ts:return {'stopped':'time','now':now}
  try:
   r=httpx.get(kit.market+'/api/forum',params={'limit':100},headers=H,timeout=20);r.raise_for_status();posts=posts_of(r.json())
  except Exception as e:return {'posted':False,'error':'forum '+str(e)[:200]}
  c=check(posts,names,now,log.get('last_ts',0))
  if c.get('stop'):return {'stopped':'dislikes','detail':c}
  if c['ok']:break
  if getattr(kit,'testing',False) or time.time()+20>deadline:return {'posted':False,'reason':'conditions','detail':c}
  time.sleep(20)
 body,lead=build_body(units,prices,int(time.time()),log)
 if not body:return {'posted':False,'reason':'no_stock_or_too_long'}
 if body==log.get('last_text'):return {'posted':False,'reason':'same_as_last','body':body}
 if getattr(kit,'testing',False):return {'posted':False,'testing':True,'body':body,'detail':c}
 r=httpx.post(kit.market+'/api/forum',json={'text':body},headers=H,timeout=20)
 try:resp=r.json()
 except:resp=r.text[:500]
 if r.status_code<300:
  log.update({'last_lead':lead,'last_text':body,'last_ts':int(time.time()),'last_resp':resp})
  log.setdefault('history',[]).append({'ts':int(time.time()),'lead':lead,'status':r.status_code})
  with open(LOG,'w',encoding='utf-8') as f:json.dump(log,f,ensure_ascii=False)
 return {'posted':r.status_code<300,'status':r.status_code,'response':resp,'body':body,'detail':c}
