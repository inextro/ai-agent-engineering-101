import json,time,statistics,math,httpx,os
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf8') as f:return json.load(f)
 except:return d
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d[k],(dict,list)):return d[k]
  for v in d.values():
   x=walk(v,keys)
   if x is not None:return x
 return None
def uexp(u):
 try:return int(float(u.get('expires_at',u.get('expiry',u.get('expiration',0)))))
 except:return 0
def compute(units,settles,prices,rules,gd,now,sales):
 by={}
 for u in units:by.setdefault(u['sku'],[]).append(u)
 out=[]
 for sku,us in by.items():
  o=prices.get(sku);old=o.get('price') if isinstance(o,dict) else o
  old=int(old) if old is not None else None;uns={}
  if us[0].get('kind')=='goods':
   cost=max(int(u['cost']) for u in us);g=(gd.get('skus') or {}).get(sku) or {};med=g.get('median_price');m6=g.get('median_price_6h');last=g.get('last_price');s6=g.get('sales_6h')
   m=m6 if s6 is not None and s6>=2 and m6 else med or last
   base=math.ceil(float(m)*.98) if m else math.ceil(cost*1.25)
   anchor=max(float(u.get('supplied_at') or now) for u in us);latest=max([float(t) for s,t in sales if s==sku] or [0]);anchor=max(anchor,latest)
   hrs=max(0,now-anchor)/3600
   if hrs>=36:
    steps=math.floor((hrs-36)/6);fl=round(cost*.85);price=max(fl,base-round(cost*.03)*steps);rule='36h step'
   else:
    fl=math.ceil(cost*1.01+210);price=max(base,fl);rule='market x0.98' if m else 'cost x1.25'
  else:
   cost=max(int(u['cost']) for u in us);fl=math.ceil(cost*1.05+210);ps=[p for s,t,p in settles if s==sku and t>=now-21600]
   hold=(rules.get('sku') or {}).get(sku) or {};active=False
   if hold:
    try:active=not hold.get('until') or datetime.fromisoformat(hold['until']).timestamp()>now
    except:pass
   if active and old:price=old;rule='hold'
   elif len(ps)>=3:
    f=float(rules.get('food_grade_c',.90) if all(str(u.get('grade')).upper()=='C' for u in us) else rules.get('food_default',.95));price=round(statistics.median(ps)*f);rule='median6h'
   else:price=old or int(cost*1.25);rule='keep'
   price=max(price,fl)
   for u in us:
    left=uexp(u)-now;uid=str(u.get('unit_id') or u.get('id') or u.get('unit') or '');c=int(u['cost']);f2=math.ceil(c*1.05+210)
    if not uid or left<=0:continue
    if left<4*3600:p=max(price*4//10,price//100+211)
    elif left<12*3600:p=max(max(price,f2)*7//10,f2)
    else:continue
    if p!=price:uns[uid]=int(p)
  out.append({'sku':sku,'name':str(us[0].get('name',''))[:30],'rule':rule,'old':old,'price':int(price),'floor':int(fl),'units':uns})
 return out
def run(args,kit):
 now=args.get('now') or time.time();prices=args.get('prices',load('prices.json',{}));rules=args.get('rules',load('price_rules.json',{}));gd=args.get('gd',load('goods_demand.json',{}));h={'authorization':'Bearer '+kit.token('shop')}
 units=args.get('units')
 if units is None:
  r=httpx.get(kit.market+'/api/inventory',headers=h,timeout=30);r.raise_for_status();units=r.json().get('units',[])
 settles=args.get('settles');sales=args.get('sales')
 if settles is None:
  settles=[];after=max(0,load('pe_state.json',{}).get('after',29000));last=after
  for _ in range(12):
   r=httpx.get(kit.market+'/api/ledger',params={'after':after,'limit':500},headers=h,timeout=40);r.raise_for_status();b=r.json();page=b if isinstance(b,list) else b.get('entries',b.get('ledger',[]))
   if not page:break
   for e in page:
    if not isinstance(e,dict):continue
    if isinstance(e.get('seq'),int):last=max(last,e['seq'])
    if 'settle' not in str(e.get('kind','')).lower():continue
    d=e.get('data') or {};s=walk(d,('sku','item','product_sku'));p=walk(d,('amount','price','paid'))
    try:
     if s is not None and p is not None:settles.append((str(s),float(e.get('ts',0)),int(float(p))))
    except:pass
   if last<=after:break
   after=last
  if not kit.testing:
   with open('pe_state.json','w') as f:json.dump({'after':max(0,last-2500)},f)
 if sales is None:
  sales=[]
  try:
   with open('sealed_sales.jsonl',encoding='utf8') as f:
    for l in f:
     try:
      e=json.loads(l);d=e.get('data') or {};s=walk(d,('sku','item','product_sku'));t=e.get('ts') or walk(d,('ts','timestamp','settled_at'))
      if s and t:sales.append((str(s),float(t)))
     except:pass
  except FileNotFoundError:pass
 table=compute(units,settles,prices,rules,gd,now,sales);changed=[r for r in table if r['old']!=r['price']]
 if not args.get('dry_run') and not kit.testing:
  for r in table:
   o=prices.get(r['sku']);o=dict(o) if isinstance(o,dict) else {}
   o.update({'price':r['price'],'floor':r['floor'],'rule':r['rule'],'updated':int(now),'units':r['units']});prices[r['sku']]=o
  with open('prices.json','w',encoding='utf8') as f:json.dump(prices,f,ensure_ascii=False)
  lg=load('price_log.json',[])
  for r in changed:lg.append({'time':datetime.now(KST).isoformat(),'ts':now,'sku':r['sku'],'old':r['old'],'new':r['price'],'reason':'price_engine '+r['rule']})
  with open('price_log.json','w',encoding='utf8') as f:json.dump(lg,f,ensure_ascii=False)
  if not load('pe_fix67.json',False):
   os.makedirs('logs',exist_ok=True)
   with open('logs/ops.log','a',encoding='utf8') as f:f.write(datetime.now(KST).isoformat()+' [수정] 가전 시장가 98% 및 36시간 이후 단계 인하 가격 오류 수정\n')
 return {'changed':len(changed),'table':table}
