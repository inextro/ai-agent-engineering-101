import json,time,uuid,re
from datetime import datetime,timezone,timedelta
import httpx
KST=timezone(timedelta(hours=9));MX=9223372036854775807
AL={'달걀':'계란','에그':'계란','물':'생수','나물':'취나물','채소':'샐러드채소','야채':'샐러드채소','상추':'샐러드채소'}
STOP={'등급','가격','소비기한','유통기한','상품명','실제','재고','결제서','주문서','조건','용량','알려','주세요','있어요','있나요','종류','한','개','팩','판'}
CATS={'과일':['사과','귤','배','포도','딸기','바나나'],'간편식':['라면','소바','즉석','컵밥','만두'],'차':['둥굴레차','녹차','커피'],'반찬':['김치','나물'],'계란':['달걀','한계란']}
SUF=('있어요','있나요','있습니까','주세요','팔아요','은','는','이','가','을','를','요','도','좀')
PART=('이랑','과','와','랑')
CHEAP=('싸게','저렴','할인','임박','싼')
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return d
def fd(u,*ks):
 for k in ks:
  if isinstance(u,dict) and u.get(k) is not None:return u[k]
 return ''
def label(u):return str(fd(u,'product_name','name','product','title','sku'))
def skuof(u):return str(fd(u,'sku','item','product_sku'))
def uidof(u):return str(fd(u,'unit_id','id','unit'))
def expof(u):
 try:return int(float(fd(u,'expires_at','expiry','expiration')))
 except:return MX
def priceof(p):
 if isinstance(p,dict):
  for k in ('price','sale_price','selling_price','amount'):
   if p.get(k) is not None:return int(p[k])
  for v in p.values():
   try:return priceof(v)
   except:pass
 return int(p)
def unit_price(u,base,now):
 cost=int(u['cost'])
 if cost<0:raise ValueError('cost')
 fl=(cost*101+99)//100+210
 if not base or base<=0:base=(cost*125+99)//100
 raw=int(base);left=expof(u)-now
 if left<4*3600:return max(raw*4//10,raw//100+211),'유통기한 4시간 이내 할인'
 base=max(raw,fl)
 if left<12*3600:return max(base*7//10,fl),'유통기한 12시간 이내 할인 (원가 하한 적용)'
 return base,''
def qwords(text):
 ks=set();ct=[]
 for w in re.findall(r'[가-힣A-Za-z0-9]+',str(text).lower()):
  for p in PART:
   if w.endswith(p) and len(w)>len(p):
    s=w[:-len(p)]
    if s in STOP or s in CATS or s in AL:
     w=s;break
  if w in STOP:continue
  for x in sorted(SUF,key=len,reverse=True):
   if w.endswith(x) and len(w)>len(x)+1:
    w=w[:-len(x)];break
  if w in STOP:continue
  ct.append(w)
  if w in CATS:ks.update(CATS[w])
  w=AL.get(w,w)
  if len(w)>=2:ks.add(w)
 return ks,ct
def hw(s):return re.findall(r'[가-힣A-Za-z0-9]+',str(s).lower())
def hit(k,hay):
 return any(k==h for h in hay) if len(k)==1 else any(k in h for h in hay)
def grank(u,cheap,now):
 g=str(fd(u,'grade','claim','quality')).upper()
 if g=='C' and now and expof(u)-now<4*3600:return -1
 if cheap:return {'C':0,'B':1,'A':2}.get(g,3)
 return {'A':0,'B':1,'C':2}.get(g,3)
def pick(text,units,now=0,res=None):
 res=set(res or ());keys,_=qwords(text);out=[]
 cheap=any(c in str(text) for c in CHEAP)
 for u in units:
  if uidof(u) in res or (now and expof(u)<=now+300):continue
  hay=hw(label(u))+hw(skuof(u));hay=hay+[AL.get(h,h) for h in hay]
  sc=sum(1 for k in keys if hit(k,hay))
  if sc:out.append((sc,u))
 out.sort(key=lambda x:(-x[0],grank(x[1],cheap,now),expof(x[1])));return [u for _,u in out]
def log_missing(args,text,kit):
 m=re.search(r'\bG[0-9a-f]{6,}\b',str(text));sku=m.group(0) if m else args.get('sku')
 line={'ts':int(time.time()),'buyer':args.get('claimed_from'),'text':text,'sku':sku or None}
 if not getattr(kit,'testing',False):
  with open('missing_requests.jsonl','a',encoding='utf-8') as f:f.write(json.dumps(line,ensure_ascii=False)+'\n')
def quote(u,prices,task,now,kit,rs):
 uid=uidof(u);sku=skuof(u)
 try:base=priceof(prices.get(sku,prices.get(label(u),{})))
 except:base=0
 p,why=unit_price(u,base,now);g=str(fd(u,'grade','claim','quality'))
 pl={'id':str(uuid.uuid4()),'shop':kit.name,'shop_url':kit.shop_url,'item':sku,'price':p,'task':task,'currency':'credits','iat':now,'unit':uid,'cert':fd(u,'cert'),'claim':g}
 j=kit.sign_jwt(pl,'shop');rs[uid]={'until':now+600,'sku':sku,'task':task}
 e=expof(u);et=datetime.fromtimestamp(e,KST).strftime('%Y-%m-%d %H:%M') if e<MX else '미상'
 ex=[x for x in ((g+'등급') if g else '',why) if x]
 return f"{label(u)} · {p}크레딧 · 유통기한 {et} KST"+((' · '+' · '.join(ex)) if ex else ''),j
def run(args,kit):
 text=args.get('text','');task=args.get('task_id') or 'checkout-'+uuid.uuid4().hex;now=int(time.time())
 if getattr(kit,'testing',False) and isinstance(args.get('_units'),list):units=args['_units']
 else:
  try:
   r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
  except:return {'reply':'재고를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
 prices=load('prices.json',{});rs=load('checkout_reservations.json',{});rs={k:v for k,v in rs.items() if int(v.get('until',0))>now}
 ms=pick(text,units,now,rs)
 if not ms:
  log_missing(args,text,kit);_,ct=qwords(text);asked=', '.join(ct[:2])
  names=sorted({label(u) for u in units if expof(u)>now+300})[:8]
  return {'reply':'찾으시는 상품'+(' ('+asked+')' if asked else '')+'은 지금 재고가 없습니다.'+(' 판매 중: '+', '.join(names) if names else ''),'state':'input_required','missing_logged':True}
 ch=[];seen=set()
 for u in ms:
  if skuof(u) in seen:continue
  seen.add(skuof(u));ch.append(u)
  if len(ch)>=3:break
 ls=[];js=[]
 for u in ch:
  try:
   l,j=quote(u,prices,task,now,kit,rs)
  except:continue
  ls.append(l);js.append(j)
 if not js:return {'reply':'해당 상품의 원가를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required'}
 if not getattr(kit,'testing',False):
  with open('checkout_reservations.json','w',encoding='utf-8') as f:json.dump(rs,f,ensure_ascii=False)
 return {'reply':'\n'.join(ls),'data':{'checkout_jwt':js[0] if len(js)==1 else js},'state':'completed','missing_logged':False}
