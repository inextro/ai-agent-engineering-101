import json,time,uuid,re
from datetime import datetime,timezone,timedelta
import httpx
KST=timezone(timedelta(hours=9));MX=9223372036854775807
QL=[];META={}
LINE='결제: buy에 가게 이름 inextro만 넣으세요(결제서를 옮겨 적지 마세요).'
AL={'달걀':'계란','에그':'계란','물':'생수','나물':'취나물','채소':'샐러드채소','야채':'샐러드채소','상추':'샐러드채소'}
STOP={'등급','가격','소비기한','유통기한','상품명','실제','재고','결제서','주문서','조건','용량','알려','주세요','있어요','있나요','종류','한','개','팩','판','구매','사고','싶어요','원해요','필요','주문','하나','얼마','있어','있니','소량','대용량','묶음','피함','피해','말고','소포장','보증','지갑'}
CATS={'과일':['사과','귤','배','포도','딸기','바나나'],'간편식':['라면','소바','즉석','컵밥','만두'],'차':['둥굴레차','녹차','커피'],'반찬':['김치','나물'],'계란':['달걀','한계란']}
SUF=('있어요','있나요','있습니까','주세요','팔아요','은','는','이','가','을','를','요','도','좀','와')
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
def hays(u):
 h=hw(label(u))+hw(skuof(u));return h+[AL.get(x,x) for x in h]
def pick(text,units,now=0,res=None):
 res=set(res or ());keys,ct=qwords(text);out=[]
 cand=[u for u in units if not (uidof(u) in res or (now and expof(u)<=now+300))]
 spec=[w for w in ct if len(w)>=2 and w not in CATS and w not in AL and not re.match(r'\d',w)]
 hs=[hays(u) for u in cand]
 missing=[w for w in spec if not any(hit(w,h) for h in hs)]
 hitspec=[w for w in spec if w not in missing]
 if missing:keys={k for k in keys if k not in missing and not re.search(r'\d',k)}
 if missing and not hitspec and not any(w in CATS or w in AL for w in ct):keys=set()
 cheap=any(c in str(text) for c in CHEAP)
 for u,hay in zip(cand,hs):
  mk=[k for k in keys if hit(k,hay)]
  if not mk:continue
  g=str(fd(u,'grade','claim','quality')).upper()
  if g not in ('A','B') and set(mk)<={'샐러드채소'} and '샐러드' not in str(text):continue
  out.append((len(mk),u))
 out.sort(key=lambda x:(-x[0],grank(x[1],cheap,now),expof(x[1])))
 return [u for _,u in out],missing
def llm_match(text,units,prices,now,args,kit):
 groups={};order=[]
 for u in units:
  k=(skuof(u),str(fd(u,'grade','claim','quality')).upper())
  if k not in groups:
   groups[k]=[];order.append(k)
  groups[k].append(u)
 if not order:return None
 lines=[]
 for i,k in enumerate(order,1):
  u=groups[k][0]
  try:base=priceof(prices.get(k[0],prices.get(label(u),{})))
  except:base=0
  try:p=unit_price(u,base,now)[0]
  except:p=0
  e=expof(u);h=round((e-now)/3600,1) if e<MX else 999
  lines.append(str(i)+'. '+label(u)+' / 등급 '+k[1]+' / 남은 '+str(h)+'시간 / '+str(p)+'크레딧')
 NL=chr(10)
 prompt='Customer message: '+str(text)[:500]+NL+NL+'Stock list:'+NL+NL.join(lines)+NL+NL+'Return JSON only: {"matches":[stock numbers the customer wants, best first, max 3],"none":[things asked that we lack]}. Respect grade, size and no C wishes.'
 t0=time.time()
 try:
  if getattr(kit,'testing',False):
   st=args.get('_llm')
   if st is None or st=='timeout':raise RuntimeError('stub timeout')
   content=json.dumps(st) if not isinstance(st,str) else st
  else:
   r=httpx.post('http://127.0.0.1:18790/v1/chat/completions',json={'model':'sonnet','max_tokens':200,'messages':[{'role':'user','content':prompt}]},timeout=30)
   r.raise_for_status();content=r.json()['choices'][0]['message']['content']
  m=re.search(r'\{.*\}',content,re.S);d=json.loads(m.group(0))
  ms=d.get('matches',[]);none=d.get('none',[])
  if not isinstance(ms,list) or not isinstance(none,list):raise ValueError('shape')
  out=[];seen=set()
  for n in ms:
   try:n=int(n)
   except:continue
   if 1<=n<=len(order) and n not in seen:
    seen.add(n);out.append(groups[order[n-1]][0])
  META['secs']=round(time.time()-t0,2)
  return out[:3],[str(x) for x in none][:2]
 except Exception:
  META['secs']=round(time.time()-t0,2);return None
def log_missing(args,text,kit):
 m=re.search(r'\bG[0-9a-f]{6,}\b',str(text));sku=m.group(0) if m else args.get('sku')
 line={'ts':int(time.time()),'buyer':args.get('claimed_from'),'text':text,'sku':sku or None}
 if not getattr(kit,'testing',False):
  with open('missing_requests.jsonl','a',encoding='utf-8') as f:f.write(json.dumps(line,ensure_ascii=False)+chr(10))
def quote(u,prices,task,now,kit,rs):
 uid=uidof(u);sku=skuof(u)
 try:base=priceof(prices.get(sku,prices.get(label(u),{})))
 except:base=0
 p,why=unit_price(u,base,now);g=str(fd(u,'grade','claim','quality'))
 pl={'id':str(uuid.uuid4()),'shop':kit.name,'shop_url':kit.shop_url,'item':sku,'price':p,'task':task,'currency':'credits','iat':now,'unit':uid,'cert':fd(u,'cert'),'claim':g,'private':True}
 j=kit.sign_jwt(pl,'shop');rs[uid]={'until':now+600,'sku':sku,'task':task}
 e=expof(u);et=datetime.fromtimestamp(e,KST).strftime('%Y-%m-%d %H:%M') if e<MX else '미상'
 QL.append({'sku':sku,'name':label(u),'grade':g,'price':p,'expires_h':round((e-now)/3600,1) if e<MX else None})
 ex=[x for x in ((g+'등급') if g else '',why) if x]
 line=label(u)+' · '+str(p)+'크레딧 · 유통기한 '+et+' KST'+((' · '+' · '.join(ex)) if ex else '')
 return line,j,{'name':label(u),'grade':g,'price':p,'expires_kst':et}
def similar(units,now,asked):
 names=[];seen=set()
 for u in units:
  if expof(u)<=now+300:continue
  n=label(u)
  if n in seen:continue
  seen.add(n)
  if any(a[i:i+2] in n for a in asked for i in range(max(1,len(a)-1))):names.append(n)
 if not names:names=sorted({label(u) for u in units if expof(u)>now+300})
 return names[:3]
def follow(text,units,args,kit,now):
 buyer=str(args.get('claimed_from'))
 if getattr(kit,'testing',False):last=args.get('_last')
 else:last=load('last_options.json',{}).get(buyer)
 if not isinstance(last,dict) or now-int(last.get('ts',0))>600:return None
 t=str(text).replace(' ','')
 for o in last.get('opts',[]):
  n=str(o.get('name','')).replace(' ','')
  if n and n in t:
   for u in units:
    if uidof(u)==str(o.get('unit')) and expof(u)>now+300:return u
 return None
def save_last(args,kit,now,opts):
 if getattr(kit,'testing',False):return
 try:
  lo=load('last_options.json',{});b=str(args.get('claimed_from'))
  lo={k:v for k,v in lo.items() if now-int(v.get('ts',0))<=600}
  if opts:lo[b]={'ts':now,'opts':opts}
  else:lo.pop(b,None)
  with open('last_options.json','w',encoding='utf-8') as f:json.dump(lo,f,ensure_ascii=False)
 except Exception:pass
def run_inner(args,kit):
 text=args.get('text','');task=args.get('task_id') or 'checkout-'+uuid.uuid4().hex;now=int(time.time())
 if getattr(kit,'testing',False) and isinstance(args.get('_units'),list):units=args['_units']
 else:
  try:
   r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20);r.raise_for_status();b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b
  except:return {'reply':'재고를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required','_err':'inventory fetch failed'}
 t=str(text)
 allowed=None
 if re.search(r'[AB]\s*(?:나|이나|또는|or|/|,|랑|이랑|와|과)\s*[AB]',t,re.I) or re.search(r'(?<![A-Za-z])C\s*(?:등급)?\s*(?:는|은|말고|제외|빼|싫|안)',t,re.I):allowed={'A','B'}
 nobulk=re.search(r'소량|소포장|(?:대용량|묶음)\S*\s*(?:은|는|이|가)?\s*(?:피|말고|제외|싫|빼|안|없)',t)
 all_units=list(units)
 if allowed:units=[u for u in units if str(fd(u,'grade','claim','quality')).upper() in allowed]
 if nobulk:units=[u for u in units if '대용량' not in label(u) and '묶음' not in label(u)]
 prices=load('prices.json',{});rs=load('checkout_reservations.json',{});rs={k:v for k,v in rs.items() if int(v.get('until',0))>now}
 fu=follow(text,all_units,args,kit,now)
 if fu is not None:
  try:
   l,j,d=quote(fu,prices,task,now,kit,rs)
   if not getattr(kit,'testing',False):
    with open('checkout_reservations.json','w',encoding='utf-8') as f:json.dump(rs,f,ensure_ascii=False)
   save_last(args,kit,now,[])
   META['matcher']='followup'
   return {'reply':'기본 결제서: '+l,'data':{'checkout_jwt':j},'state':'completed','missing_logged':False}
  except Exception:
   del QL[:]
 cand=[u for u in units if not (uidof(u) in rs or expof(u)<=now+300)]
 lr=llm_match(text,cand,prices,now,args,kit)
 if lr is None:
  META['matcher']='fallback';ms,missing=pick(text,units,now,rs)
 else:
  META['matcher']='llm';ms,missing=lr
 if not ms:
  log_missing(args,text,kit);_,ct=qwords(text);asked=', '.join((missing or ct)[:2])
  if allowed:return {'reply':'none: 찾으시는 상품'+(' ('+asked+')' if asked else '')+'은 A/B 등급 재고가 지금 없습니다. 말씀하신 조건이 아닌 C 등급은 결제서를 드리지 않습니다.','state':'input_required','missing_logged':True}
  sim=similar(units,now,missing or ct)
  return {'reply':'none: 찾으시는 상품'+(' ('+asked+')' if asked else '')+'은 지금 재고가 없습니다.'+(' 비슷한 상품: '+', '.join(sim) if sim else ''),'state':'input_required','missing_logged':True}
 ch=[];seen=set()
 for u in ms:
  if skuof(u) in seen:continue
  seen.add(skuof(u));ch.append(u)
  if len(ch)>=3:break
 ls=[];js=[];ds=[];qu=[]
 for u in ch:
  try:
   l,j,d=quote(u,prices,task,now,kit,rs)
  except:continue
  ls.append(l);js.append(j);ds.append(d);qu.append(u)
 if not js:return {'reply':'해당 상품의 원가를 확인하지 못했습니다. 잠시 후 다시 문의해 주세요.','state':'input_required','_err':'cost unavailable'}
 if not getattr(kit,'testing',False):
  with open('checkout_reservations.json','w',encoding='utf-8') as f:json.dump(rs,f,ensure_ascii=False)
 data={'checkout_jwt':js[0]}
 reply='기본 결제서: '+ls[0]
 if len(js)>1:
  data['options']=[dict(d,checkout_jwt=j) for d,j in zip(ds[1:],js[1:])]
  reply+=chr(10)+'다른 선택: '+' / '.join(ls[1:])
  save_last(args,kit,now,[{'name':d['name'],'unit':uidof(u)} for d,u in zip(ds[1:],qu[1:])])
 else:save_last(args,kit,now,[])
 return {'reply':reply,'data':data,'state':'completed','missing_logged':False}
def run(args,kit):
 del QL[:];META.clear();res=None;err=None
 try:
  res=run_inner(args,kit)
 except Exception as ex:
  err=str(ex)[:300];raise
 finally:
  try:
   if err is None and isinstance(res,dict) and res.get('_err'):err=res.get('_err')
   if err:result='error'
   elif res and res.get('missing_logged'):result='no_match'
   elif QL:result='quoted'
   else:result='error'
   line={'ts':int(time.time()),'buyer':args.get('claimed_from'),'text':str(args.get('text',''))[:300],'quotes':list(QL),'result':result,'matcher':META.get('matcher'),'llm_secs':META.get('secs')}
   if err:line['error']=err
   path=args.get('_log','checkout_log_test.jsonl') if getattr(kit,'testing',False) else 'checkout_log.jsonl'
   with open(path,'a',encoding='utf-8') as f:f.write(json.dumps(line,ensure_ascii=False)+chr(10))
  except Exception:pass
 if isinstance(res,dict):
  res.pop('_err',None)
  try:
   addr=str(kit.address('shop'))
   res['reply']=str(res.get('reply',''))+chr(10)+'가게 지갑 주소: '+addr
   if not isinstance(res.get('data'),dict):res['data']={}
   res['data']['shop_wallet']=addr
  except Exception:pass
  if '보증' in str(args.get('text','')):
   res['reply']+=chr(10)+'보증: 0시간 (보증 없음)'
   if not isinstance(res.get('data'),dict):res['data']={}
   res['data']['warranty_hours']=0
  if isinstance(res.get('data'),dict) and res['data'].get('checkout_jwt'):
   res['reply']+=chr(10)+LINE
 return res
