import json,time,uuid,re
from datetime import datetime,timezone,timedelta
import httpx
KST=timezone(timedelta(hours=9));MAXEXP=9223372036854775807
ALIASES={'달걀':'계란','에그':'계란','계란':'계란','물':'생수','나물':'취나물','채소':'샐러드채소','야채':'샐러드채소','상추':'샐러드채소','김치':'김치','사과':'사과','두부':'두부'}
SUFFIXES=('있어요','있나요','있습니까','주세요','팔아요','은','는','이','가','을','를','요','도','좀')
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
def floor_price(cost):return (cost*101+99)//100+210
def unit_price(u,base,now):
 cost=int(u['cost'])
 if cost<0:raise ValueError('invalid cost')
 fl=floor_price(cost)
 if not base or base<=0:base=(cost*125+99)//100
 raw=int(base);left=expof(u)-now
 if left<4*3600:return max(raw*4//10,raw//100+211),'유통기한 4시간 이내 할인'
 base=max(raw,fl)
 if left<12*3600:return max(base*7//10,fl),'유통기한 12시간 이내 할인 (원가 하한 적용)'
 return base,''
def words(s):
 out=[]
 for w in re.findall(r'[가-힣A-Za-z0-9]+',str(s).lower()):
  for x in sorted(SUFFIXES,key=len,reverse=True):
   if w.endswith(x) and len(w)>len(x)+1:w=w[:-len(x)];break
  w=ALIASES.get(w,w)
  if len(w)>=2:out.append(w)
 return out
def pick(text,units,prices,now=0,reserved=None):
 reserved=set(reserved or ());keys=set(words(text));out=[]
 for u in units:
  if str(field(u,'unit_id','id','unit')) in reserved:continue
  if now and expof(u)<=now+300:continue
  hay=words(label(u))+words(skuof(u));score=sum(1 for k in keys if any(k in h for h in hay))
  if score:out.append((score,u))
 out.sort(key=lambda x:(-x[0],expof(x[1])));return [u for _,u in out]
def log_missing(args,text,kit):
 m=re.search(r'\bG[0-9a-f]{6,}\b',str(text));sku=m.group(0) if m else args.get('sku')
 line={'ts':int(time.time()),'buyer':args.get('claimed_from'),'text':text,'sku':sku or None}
 if not getattr(kit,'testing',False):
  with open('missing_requests.jsonl','a',encoding='utf-8') as f:f.write(json.dumps(line,ensure_ascii=False)+'\n')
 return line
def run(args,kit):
 text=args.get('text','');task=args.get('task_id') or 'checkout-'+uuid.uuid4().hex;now=int(time.time())
 if getattr(kit,'testing',False) and isinstance(args.get('_units'),list):units=args['_units']
 else:
  try:
   r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
  except:return {'reply':'재고를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
 prices=load('prices.json',{});rs=load('checkout_reservations.json',{});rs={k:v for k,v in rs.items() if int(v.get('until',0))>now};ms=pick(text,units,prices,now,rs)
 if not ms:
  log_missing(args,text,kit)
  names=sorted({label(u) for u in units if expof(u)>now+300})[:8]
  return {'reply':'찾으시는 상품은 지금 재고가 없습니다.'+(' 판매 중: '+', '.join(names) if names else ''),'state':'input_required','missing_logged':True}
 u=ms[0];uid=str(field(u,'unit_id','id','unit'));sku=skuof(u)
 try:base=priceof(prices.get(sku,prices.get(label(u),{})))
 except:base=0
 try:p,why=unit_price(u,base,now)
 except:return {'reply':'해당 상품의 원가를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
 grade=str(field(u,'grade','claim','quality'));payload={'id':str(uuid.uuid4()),'shop':kit.name,'shop_url':kit.shop_url,'item':sku,'price':p,'task':task,'currency':'credits','iat':now,'unit':uid,'cert':field(u,'cert'),'claim':grade};jwt=kit.sign_jwt(payload,'shop');rs[uid]={'until':now+600,'sku':sku,'task':task}
 if not getattr(kit,'testing',False):
  with open('checkout_reservations.json','w',encoding='utf-8') as f:json.dump(rs,f,ensure_ascii=False)
 e=expof(u);et=datetime.fromtimestamp(e,KST).strftime('%Y-%m-%d %H:%M') if e<MAXEXP else '미상';extra=[]
 if grade:extra.append(grade+'등급')
 if why:extra.append(why)
 note=(' · '+' · '.join(extra)) if extra else ''
 return {'reply':f'{label(u)} · {p}크레딧 · 유통기한 {et} KST{note}','data':{'checkout_jwt':jwt},'state':'completed','missing_logged':False}
