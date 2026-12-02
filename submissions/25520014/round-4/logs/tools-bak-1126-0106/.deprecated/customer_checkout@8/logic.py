import json,time,uuid
from datetime import datetime,timezone,timedelta
import httpx
KST=timezone(timedelta(hours=9)); MAXEXP=9223372036854775807
ALIASES={'달걀':'계란','에그':'계란','계란':'계란','물':'생수'}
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
 try:return int(field(u,'expires_at','expiry','expiration'))
 except:return MAXEXP
def priceof(p):
 if isinstance(p,dict):
  for k in ('price','sale_price','selling_price','amount'):
   if p.get(k) is not None:return int(p[k])
  for v in p.values():
   try:return priceof(v)
   except:pass
 return int(p)
def norm(s):
 s=str(s or '').lower()
 for a,b in ALIASES.items():s=s.replace(a,b)
 return s
def pick(text,units,prices,now=0,reserved=None):
 reserved=set(reserved or ()); raw=norm(text)
 keys=[v for k,v in ALIASES.items() if k in str(text).lower()]
 keys += [raw]
 out=[]
 for u in units:
  uid=str(field(u,'unit_id','id','unit'))
  if uid in reserved:continue
  n=norm(label(u)); s=norm(skuof(u))
  if any(k and (k in n or k in s) for k in keys):out.append(u)
 out.sort(key=expof);return out
def run(args,kit):
 text=args.get('text','');task=args.get('task_id') or 'checkout-'+uuid.uuid4().hex;now=int(time.time())
 try:
  r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20)
  if r.status_code!=200:raise Exception()
  b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
 except:
  return {'reply':'재고를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
 prices=load('prices.json',{});rs=load('checkout_reservations.json',{});rs={k:v for k,v in rs.items() if int(v.get('until',0))>now}
 ms=pick(text,units,prices,now,rs)
 if not ms:
  seen=set();a=[]
  for u in units:
   if str(field(u,'unit_id','id','unit')) in rs:continue
   try:p=priceof(prices.get(skuof(u),prices.get(label(u),{})))
   except:continue
   z=(skuof(u),label(u),p)
   if z not in seen:a.append(f'{label(u)} {p}크레딧');seen.add(z)
  return {'reply':'현재 재고가 없습니다.' if not a else '현재 재고: '+', '.join(a),'state':'input_required'}
 u=ms[0];uid=str(field(u,'unit_id','id','unit'));sku=skuof(u)
 try:p=priceof(prices.get(sku,prices.get(label(u),{})))
 except:p=0
 grade=str(field(u,'grade','claim','quality'));payload={'id':str(uuid.uuid4()),'shop':kit.name,'shop_url':kit.shop_url,'item':sku,'price':p,'task':task,'currency':'credits','iat':now,'unit':uid,'cert':field(u,'cert'),'claim':grade};jwt=kit.sign_jwt(payload,'shop');rs[uid]={'until':now+600,'sku':sku,'task':task}
 if not getattr(kit,'testing',False):
  try:
   with open('checkout_reservations.json','w',encoding='utf-8') as f:json.dump(rs,f,ensure_ascii=False)
  except:pass
 e=expof(u);et=datetime.fromtimestamp(e,KST).strftime('%Y-%m-%d %H:%M') if e<MAXEXP else '미상'
 return {'reply':f'{label(u)} · {p}크레딧 · {grade} · {et} KST','data':{'checkout_jwt':jwt},'state':'completed'}
