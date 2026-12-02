import json,time,httpx
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
WORDS=['두부','우유','커피','두유','된장','요거트','과일','사과','보리차','라면','김치','계란','쌀']
GROUPS={'휴지':['휴지','화장지','티슈','크리넥스','두루마리'],'물티슈':['물티슈'],'세제':['세제'],'치약':['치약'],'칫솔':['칫솔'],'샴푸':['샴푸'],'비누':['비누'],'청소포':['청소포'],'수세미':['수세미']}
CATS=('이미용','청소','생활잡화','주방용품')
CAP=20000; GCAP=30000; GLIST=30000
CACHE='sealed_sales.jsonl'
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f: return json.load(f)
 except Exception: return d
def load_cache():
 c={}
 try:
  for l in open(CACHE,encoding='utf-8'):
   try:
    o=json.loads(l); c[o['seq']]=o
   except Exception: pass
 except Exception: pass
 return c
def settle_data(e,me,opener):
 d=e.get('data') or {}
 if d.get('sealed') and not d.get('sku'):
  if str(d.get('shop'))!=me or opener is None: return None
  d=opener(e.get('seq'),e.get('ts'))
  if not isinstance(d,dict): return None
 return d
def clist(cat):
 l=cat if isinstance(cat,list) else (cat.get('items') or cat.get('skus') or cat.get('catalog') or []) if isinstance(cat,dict) else []
 if isinstance(l,dict): l=[dict(v,sku=k) if isinstance(v,dict) else {'sku':k} for k,v in l.items()]
 return [e for e in l if isinstance(e,dict) and e.get('sku')]
def ucost(e):
 for k in ('wholesale','wholesale_price','unit_cost','cost','supply_price','price','list_price'):
  try:
   v=float(e.get(k))
   if v>0: return v
  except Exception: pass
 return 0
def plan(cat,asks,sold,onhand,tlog,now,words):
 cnt={w:sum(1 for a in asks if w in a) for w in words}
 want=[w for w in words if cnt[w]>=2]
 out=[];spent=0
 for w in sorted(want,key=lambda x:-cnt[x]):
  best=None
  for e in clist(cat):
   s=e['sku']
   if e.get('kind')!='food' or w not in str(e.get('name','')): continue
   try:
    if float(e.get('shelf_hours') or 0)<48: continue
   except Exception: continue
   if sold.get(s,0)<1 or s in onhand: continue
   t=[x for x in tlog if x.get('sku')==s]
   if t and now-max(float(x.get('ts',0)) for x in t)<3*86400: continue
   c=ucost(e)
   if c<=0: continue
   if best is None or sold[s]>sold[best[0]]: best=(s,c,e)
  if not best: continue
  q=2 if cnt[w]>=4 else 1
  while q>=1 and spent+best[1]*q>CAP: q-=1
  if q<1 or any(o['sku']==best[0] for o in out): continue
  spent+=best[1]*q
  out.append({'sku':best[0],'q':q,'cost':best[1],'rank':None,'mu':None,'cr':None,'trial_word':w,'asks_6h':cnt[w]})
  if len(out)>=2: break
 return out
def plan_goods(cat,asks,sold,med,onhand,tlog,now):
 cnt={g:sum(1 for a in asks if any(k in a for k in ks)) for g,ks in GROUPS.items()}
 for g in sorted([g for g in cnt if cnt[g]>=2],key=lambda x:-cnt[x]):
  best=None
  for e in clist(cat):
   s=e['sku']; nm=str(e.get('name',''))
   if e.get('kind')!='goods' or not any(k in nm for k in GROUPS[g]): continue
   if not any(c in str(e.get('category','')) for c in CATS): continue
   try:
    lp=float(e.get('list_price') or 0)
   except Exception: continue
   if lp<=0 or lp>GLIST: continue
   if sold.get(s,0)<1 or s in onhand: continue
   t=[x for x in tlog if x.get('sku')==s]
   if t and now-max(float(x.get('ts',0)) for x in t)<2*86400: continue
   c=ucost(e)
   if c<=0 or c>GCAP: continue
   if best is None or sold[s]>sold[best[0]]: best=(s,c)
  if best: return [{'sku':best[0],'q':1,'cost':best[1],'rank':None,'mu':None,'cr':None,'trial_goods':True,'trial_word':g,'asks_6h':cnt[g],'median24':med.get(best[0])}]
 return []
def run(args,kit):
 now=time.time(); words=args.get('words') or WORDS
 if kit.testing and 'test_cat' in args:
  tl=args.get('test_tlog',[]); oh=set(args.get('test_onhand',[])); a=args.get('test_asks',[]); so=args.get('test_sold',{})
  return {'items':plan(args['test_cat'],a,so,oh,tl,now,words)+plan_goods(args['test_cat'],a,so,args.get('test_med',{}),oh,tl,now)}
 asks=[]
 try:
  with open('missing_requests.jsonl',encoding='utf-8') as f:
   for ln in f:
    try:
     j=json.loads(ln)
     if now-float(j.get('ts',0))<=6*3600: asks.append(str(j.get('text','')))
    except Exception: pass
 except FileNotFoundError: pass
 base=kit.market.rstrip('/'); H={'authorization':'Bearer '+kit.token('shop')}
 sold={}; amts={}
 cache=load_cache()
 with httpx.Client(timeout=20) as c:
  def opener(seq,ts):
   if seq in cache: return cache[seq].get('data')
   try:
    r=httpx.get(base+'/api/ledger/sealed',params={'seq':seq},headers=H,timeout=30)
    if r.status_code!=200: return None
    b=r.json()
   except Exception: return None
   d=b.get('data') if isinstance(b,dict) and isinstance(b.get('data'),dict) else b
   if not isinstance(d,dict): return None
   cache[seq]={'seq':seq,'ts':ts,'data':d}
   try:
    with open(CACHE,'a',encoding='utf-8') as f: f.write(json.dumps(cache[seq],ensure_ascii=False)+'\n')
   except Exception: pass
   return d
  cat=c.get(base+'/api/catalog',headers=H).json()
  inv=c.get(base+'/api/inventory',headers=H).json(); units=inv['units'] if isinstance(inv,dict) else inv
  onhand={str(u.get('sku')) for u in units if isinstance(u,dict)}
  after=0
  for _ in range(200):
   r=c.get(base+'/api/ledger',params={'after':after,'limit':500},headers=H)
   if r.status_code==429:
    time.sleep(3); continue
   r.raise_for_status(); j=r.json(); recs=j if isinstance(j,list) else (j.get('records') or j.get('entries') or [])
   if not recs: break
   prev=after
   for e in recs:
    try: after=max(after,int(e.get('seq',after)))
    except Exception: pass
    if 'settle' in str(e.get('kind','')):
     try: t=float(e.get('ts'))
     except Exception: continue
     if now-t<=86400:
      d=settle_data(e,kit.name,opener)
      if not d: continue
      s=d.get('sku')
      if s:
       s=str(s); sold[s]=sold.get(s,0)+1
       try: amts.setdefault(s,[]).append(float(d.get('amount')))
       except Exception: pass
   if after<=prev: break
 med={}
 for s,v in amts.items():
  v.sort(); med[s]=int(v[len(v)//2])
 tlog=load('trial_log.json',[])
 items=plan(cat,asks,sold,onhand,tlog,now,words)+plan_goods(cat,asks,sold,med,onhand,tlog,now)
 if items and not args.get('dry_run'):
  for it in items: tlog.append({'sku':it['sku'],'ts':int(now),'time_kst':datetime.now(KST).strftime('%Y-%m-%d %H:%M'),'qty':it['q'],'cost':it['cost'],'goods':bool(it.get('trial_goods'))})
  with open('trial_log.json','w',encoding='utf-8') as f: json.dump(tlog,f,ensure_ascii=False)
 return {'items':items,'asks_6h':len(asks)}
