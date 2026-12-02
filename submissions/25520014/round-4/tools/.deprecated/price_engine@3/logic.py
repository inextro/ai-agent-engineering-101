import json,time,statistics,math,httpx
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except Exception:return d
def curp(p):
 if isinstance(p,dict):
  v=p.get('price');return int(v) if v is not None else None
 return int(p) if p is not None else None
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d.get(k),(dict,list)):return d[k]
  for v in d.values():
   r=walk(v,keys)
   if r is not None:return r
 return None
def hold_active(rules,sku,now):
 m=(rules.get('sku') or {}).get(sku)
 if not m:return False
 u=m.get('until')
 if not u:return True
 try:
  t=datetime.fromisoformat(u)
  if t.tzinfo is None:t=t.replace(tzinfo=KST)
  return t.timestamp()>now
 except Exception:return False
def cl(x):
 return int(math.ceil(x-1e-6))
def compute(units,settles,prices,rules,gd,now):
 by={}
 for u in units:by.setdefault(u['sku'],[]).append(u)
 fd=float(rules.get('food_default',0.95));fc=float(rules.get('food_grade_c',0.90))
 out=[]
 for sku,us in by.items():
  old=curp(prices.get(sku));name=str(us[0].get('name',''))[:30]
  if us[0].get('kind')=='goods':
   g=(gd.get('skus') or {}).get(sku) or {}
   med=g.get('median_price');m6=g.get('median_price_6h');last=g.get('last_price');s6=g.get('sales_6h')
   cost=max(int(u['cost']) for u in us)
   hrs=max((now-float(u.get('supplied_at') or now))/3600 for u in us)
   fl=cl(cost*1.01+210+cost*0.005*hrs)
   if s6 is not None and s6>=2 and m6:
    base=cl(m6*0.99);rule='median6h x0.99'
   else:
    c=[x for x in (med,last) if x]
    if c:
     base=cl(min(c)*0.99);rule='min(median,last) x0.99'
    else:
     base=old or int(cost*1.25);rule='keep'
   if s6==0 and hrs>=2:
    base=min(base,int(round(cost*1.10)));rule='dead demand cost x1.10'
   if hrs>36:
    base=fl;rule='36h cost floor'
   elif hrs>12:
    c=int(round(cost*1.10))
    if c<base:
     base=c;rule='12h cost x1.10'
   price=max(base,fl)
  else:
   cost=min(int(u['cost']) for u in us)
   fl=int(cost*1.01+210+0.999)
   ps=[p for s,t,p in settles if s==sku and t>=now-6*3600]
   if hold_active(rules,sku,now) and old:
    price=old;rule='hold (할일30 until)'
   elif len(ps)>=3:
    f=fc if all(str(u.get('grade')).upper()=='C' for u in us) else fd
    price=int(round(statistics.median(ps)*f));rule='median6h x%.2f'%f
   else:
    price=old or int(cost*1.25);rule='keep (settles<3)'
   price=max(price,fl)
  out.append({'sku':sku,'name':name,'rule':rule,'old':old,'price':price})
 return out
def run(args,kit):
 now=args.get('now') or time.time()
 h={'authorization':'Bearer '+kit.token('shop')}
 prices=args['prices'] if 'prices' in args else load('prices.json',{})
 rules=args['rules'] if 'rules' in args else load('price_rules.json',{'food_default':0.95,'food_grade_c':0.90,'sku':{}})
 gd=args['gd'] if 'gd' in args else load('goods_demand.json',{})
 if 'units' in args:units=args['units']
 else:units=httpx.get(kit.market+'/api/inventory',headers=h,timeout=30).json().get('units',[])
 if 'settles' in args:settles=args['settles']
 else:
  settles=[];after=max(0,(load('pe_state.json',{}).get('after',29000)));last=after;pages=0
  while pages<12:
   r=httpx.get(kit.market+'/api/ledger',params={'after':after,'limit':500},headers=h,timeout=40);pages+=1
   if r.status_code!=200:break
   b=r.json();page=b if isinstance(b,list) else (b.get('entries') or b.get('ledger') or [])
   if not page:break
   for e in page:
    if not isinstance(e,dict):continue
    s=e.get('seq')
    if isinstance(s,int):last=max(last,s)
    if 'settle' not in str(e.get('kind','')).lower():continue
    d=e.get('data') or {}
    sku=walk(d,('sku','item','product_sku'));pr=walk(d,('amount','price','paid'))
    if sku is None or pr is None:continue
    try:settles.append((str(sku),float(e.get('ts',0)),int(float(pr))))
    except Exception:pass
   if last<=after:break
   after=last
  if not kit.testing:
   try:
    with open('pe_state.json','w') as f:json.dump({'after':max(0,last-2500)},f)
   except Exception:pass
 table=compute(units,settles,prices,rules,gd,now)
 changed=[r for r in table if r['old']!=r['price']]
 for r in changed:
  o=prices.get(r['sku'])
  if isinstance(o,dict):o['price']=r['price']
  else:prices[r['sku']]=r['price']
 if changed and not args.get('dry_run') and not kit.testing:
  with open('prices.json','w',encoding='utf-8') as f:json.dump(prices,f,ensure_ascii=False)
  lg=load('price_log.json',[])
  for r in changed:
   lg.append({'time':datetime.now(KST).isoformat(),'ts':now,'sku':r['sku'],'old':r['old'],'new':r['price'],'reason':'price_engine '+r['rule']})
  with open('price_log.json','w',encoding='utf-8') as f:json.dump(lg,f,ensure_ascii=False)
 return {'changed':len(changed),'table':table}
