import httpx, json, time
from datetime import datetime, timezone, timedelta
DAY_LIMIT=150000; WIN_LIMIT=100000; STOCK_LIMIT=400000; BAL_FLOOR=3000000; MAXQ=6
TRIAL_FOOD=20000; TRIAL_GOODS=30000
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f: return json.load(f)
 except FileNotFoundError: return d
def save(p,o):
 with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False)
def norm(s):
 s=str(s or '').strip().lower().rstrip('/')
 for suf in ('/.well-known/agent-card.json','/.well-known/agent.json'):
  if s.endswith(suf): s=s[:-len(suf)]
 return s.rstrip('/')
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d.get(k),(dict,list)): return d[k]
  for v in d.values():
   x=walk(v,keys)
   if x is not None: return x
 return None
def tsf(x):
 try: return float(x)
 except Exception:
  try: return datetime.fromisoformat(str(x).replace('Z','+00:00')).timestamp()
  except Exception: return None
def day_start(now):
 d=datetime.fromtimestamp(float(now),KST).replace(hour=0,minute=0,second=0,microsecond=0)
 return d.timestamp()
def spent(log,now,closes=None):
 today=window=0; ds=day_start(now)
 for e in log:
  if not isinstance(e,dict) or not (e.get('tx_hash') or e.get('tx') or e.get('paid')): continue
  t=float(e.get('t',0)); a=int(e.get('total') or e.get('paid_total') or 0)
  if t>=ds: today+=a
  if closes is not None and e.get('window_closes') is not None and abs(float(e['window_closes'])-float(closes))<1: window+=a
 return today,window
def net_today(cost,rev): return int(cost)-int(rev)
def is_mine(e,mes,name):
 d=e.get('data') or {}
 sh=walk(d,('shop','seller')) if isinstance(d,dict) else None
 if sh is None: return False
 n=norm(sh)
 return n in mes or n.split('/')[-1]==str(name).strip().lower()
def join_urls(recs,name):
 out=set()
 for e in recs:
  if isinstance(e,dict) and str(e.get('kind',''))=='join':
   d=e.get('data') or {}
   if str(d.get('name','')).strip().lower()==str(name).strip().lower() and d.get('url'): out.add(norm(d['url']))
 return out
def settle_data(e,opener):
 d=e.get('data') or {}
 if not isinstance(d,dict): return {}
 if walk(d,('sku',)) is None and d.get('sealed') is not None and opener:
  try: o=opener(e.get('seq'))
  except Exception: o=None
  if isinstance(o,dict): return o
 return d
def rev_from(recs,mes,name,since,opener=None):
 mes=set(mes)|join_urls(recs,name); tot=0
 for e in recs:
  if not isinstance(e,dict) or 'settle' not in str(e.get('kind','')).lower(): continue
  t=tsf(e.get('ts') or e.get('t')) or 0
  if t<since: continue
  if is_mine(e,mes,name):
   d=settle_data(e,opener)
   try: tot+=int(float(walk(d,('amount','price','paid')) or 0))
   except Exception: pass
 return tot
def sales_from(recs,mes,name,since,costs,opener=None):
 mes=set(mes)|join_urls(recs,name); out={}
 for e in recs:
  if not isinstance(e,dict) or 'settle' not in str(e.get('kind','')).lower(): continue
  t=tsf(e.get('ts') or e.get('t')) or 0
  if t<since or not is_mine(e,mes,name): continue
  d=settle_data(e,opener)
  sku=walk(d,('sku',))
  if sku is None: continue
  sku=str(sku)
  try: amt=float(walk(d,('amount','price','paid')) or 0)
  except Exception: amt=0
  try: fee=float(walk(d,('shop_fee','fee')) or 0)
  except Exception: fee=0
  s=out.setdefault(sku,{'n':0,'profit':0.0}); s['n']+=1; s['profit']+=amt-fee-float(costs.get(sku,0) or 0)
 return out
def mes_of(kit,base): return {norm(x) for x in [kit.name,getattr(kit,'shop_url',''),base+'/shop/'+str(kit.name)] if x}
def ledger_recs(c,base,H,since):
 allrecs=[]; after=0
 for _ in range(200):
  r=c.get(base+'/api/ledger',params={'after':after,'limit':500},headers=H)
  if r.status_code==429:
   time.sleep(3); continue
  r.raise_for_status(); j=r.json()
  recs=j if isinstance(j,list) else (j.get('records') or j.get('entries') or j.get('ledger') or [])
  if not recs: break
  prev=after
  for e in recs:
   if isinstance(e,dict):
    try: after=max(after,int(e.get('seq',after)))
    except Exception: pass
    if e.get('kind')=='join' or (tsf(e.get('ts')) or 0)>=since: allrecs.append(e)
  if after<=prev: break
 return allrecs
def parse_sealed(b,seq):
 if isinstance(b,list):
  pick=None
  for x in b:
   if isinstance(x,dict) and x.get('seq')==seq: pick=x; break
  if pick is None and b and isinstance(b[0],dict): pick=b[0]
  b=pick
 if not isinstance(b,dict): raise ValueError('shape')
 o=b.get('data') if isinstance(b.get('data'),dict) else b
 if not isinstance(o,dict): raise ValueError('shape')
 return o
def make_opener(c,base,H,errs):
 cache={}
 try:
  with open('sealed_sales.jsonl',encoding='utf-8') as f:
   for line in f:
    try:
     x=json.loads(line); cache[x['seq']]=x['data']
    except Exception: pass
 except Exception: pass
 newly=[]
 def opener(seq):
  if seq in cache: return cache[seq]
  try:
   r=c.get(base+'/api/ledger/sealed',params={'seq':seq},headers=H); r.raise_for_status(); o=parse_sealed(r.json(),seq)
   cache[seq]=o; newly.append({'seq':seq,'ts':int(time.time()),'data':o}); return o
  except Exception as ex:
   errs.append('sealed %s: %s'%(seq,str(ex)[:80])); return None
 return opener,newly
def good_stock(units,now):
 d={}
 for u in units if isinstance(units,list) else []:
  if not isinstance(u,dict): continue
  g=str(u.get('grade') or u.get('claim') or u.get('quality') or '').upper()
  try: e=float(u.get('expires_at'))
  except Exception: continue
  if g in ('A','B') and e-now>86400:
   s=str(u.get('sku')); d[s]=d.get(s,0)+1
 return d
def onhand_of(units):
 d={}
 for u in units if isinstance(units,list) else []:
  if isinstance(u,dict):
   s=str(u.get('sku')); d[s]=d.get(s,0)+1
 return d
def food_cost(units,kinds):
 t=0
 for u in units if isinstance(units,list) else []:
  if isinstance(u,dict) and kinds.get(str(u.get('sku')))=='food':
   try: t+=int(u.get('cost') or 0)
   except Exception: pass
 return t
def apply_stock(items,units,now):
 gs=good_stock(units,now); out=[]
 for it in items if isinstance(items,list) else []:
  if not isinstance(it,dict): out.append(it); continue
  try: rk=int(it.get('rank')) if it.get('rank') is not None else None
  except Exception: rk=None
  if rk is not None and rk<=10: it=dict(it,stock=gs.get(str(it.get('sku')).strip(),0))
  out.append(it)
 return out
def clean(items,kinds,shelf=None,sales=None,onhand=None):
 shelf=shelf or {}; sales=sales or {}; onhand=onhand or {}
 out=[];rej=[]
 for it in items if isinstance(items,list) else []:
  try: sku=str(it['sku']).strip(); q=int(it['q'])
  except Exception: rej.append({'item':str(it)[:60],'reason':'invalid_item'}); continue
  tg=bool(it.get('trial_goods')); tr=bool(it.get('trial')) or tg
  need='goods' if tg else 'food'
  if kinds.get(sku)!=need: rej.append({'sku':sku,'reason':'not_food'}); continue
  if tr:
   sh=shelf.get(sku)
   try: shf=float(sh) if sh is not None else None
   except Exception: shf=None
   if shf is not None and shf<=48 and not tg: rej.append({'sku':sku,'reason':'short_shelf'}); continue
   if onhand.get(sku,0)>0: rej.append({'sku':sku,'reason':'trial_in_stock'}); continue
   qq=1 if tg else min(max(q,1),2)
   out.append(dict(it,sku=sku,q=qq,rank=None,_n24=0,_p24=0,_trial=True,_tg=tg)); continue
  rk=it.get('rank')
  try: rk=int(rk) if rk is not None else None
  except Exception: rk=None
  sh=shelf.get(sku)
  if sh is None: sh=it.get('shelf_hours')
  try: sh=float(sh) if sh is not None else None
  except Exception: sh=None
  short=sh is not None and sh<=48
  top=rk is not None and rk<=10
  if short and not top: rej.append({'sku':sku,'reason':'short_shelf'}); continue
  sl=sales.get(sku) or {'n':0,'profit':0}
  if onhand.get(sku,0)>=3 and sl['n']==0: rej.append({'sku':sku,'reason':'slow_on_hand'}); continue
  if top:
   tgt=5 if int(it.get('settles_6h') or 0)>=50 else 3
   q=max(0,tgt-int(it.get('stock') or 0))
  if short: q=min(q,1)
  if q<1: continue
  out.append(dict(it,sku=sku,q=min(q,MAXQ),rank=rk,_n24=sl['n'],_p24=sl['profit']))
 def key(x):
  if x.get('_trial'): return (3,0,0)
  if x['_n24']>=2 and x['_p24']>0: return (0,-x['_p24'],0)
  if x.get('rank') is not None and x['rank']<=10: return (1,x['rank'],-x['q'])
  return (2,x['rank'] if x.get('rank') else 99,-x['q'])
 out.sort(key=key); return out,rej
def plan(items,bal,net,win,stock,wl=WIN_LIMIT):
 if bal<BAL_FLOOR: return [],'balance_below_floor'
 buys=[];why=None;tsp={'f':0,'g':0}
 for it in items:
  tot=int(float(it.get('cost') or 0)*it['q'])
  if it.get('_trial'):
   k='g' if it.get('_tg') else 'f'
   if tsp[k]+tot>(TRIAL_GOODS if k=='g' else TRIAL_FOOD): continue
   tsp[k]+=tot
  if win+tot>wl: why='window_limit';break
  if net+tot>DAY_LIMIT: why='daily_limit';break
  if stock+tot>STOCK_LIMIT: why='stock_limit';break
  if bal-tot<BAL_FLOOR: why='balance_after_below_floor';break
  win+=tot;net+=tot;stock+=tot;buys.append(it)
 return buys,why
def cat_list(cat):
 lst=cat if isinstance(cat,list) else (cat.get('items') or cat.get('skus') or cat.get('catalog') or []) if isinstance(cat,dict) else []
 if isinstance(lst,dict): lst=[dict(v,sku=k) if isinstance(v,dict) else {'sku':k} for k,v in lst.items()]
 return lst
def kinds_of(cat):
 m={}
 for e in cat_list(cat):
  if isinstance(e,dict) and e.get('sku'): m[e['sku']]=e.get('kind')
 return m
def shelf_of(cat):
 m={}
 for e in cat_list(cat):
  if isinstance(e,dict) and e.get('sku') and e.get('shelf_hours') is not None: m[e['sku']]=e.get('shelf_hours')
 return m
def run(args,kit):
 t0=time.time(); items=args.get('items')
 if kit.testing and 'test_parse' in args:
  return {'parsed':parse_sealed(args['test_parse'],args.get('seq'))}
 if kit.testing and isinstance(args.get('test_ledger'),list):
  mes=mes_of(kit,'https://market.ourolabs.ai'); stub=args.get('sealed_stub') or {}
  op=lambda s: stub.get(s)
  return {'revenue_today':rev_from(args['test_ledger'],mes,kit.name,float(args.get('since',0)),op),'sales':sales_from(args['test_ledger'],mes,kit.name,float(args.get('since',0)),{},op)}
 if kit.testing and args.get('test_food_cost'):
  return {'food_cost':food_cost(args['test_food_cost']['units'],args['test_food_cost']['kinds'])}
 if not isinstance(items,list) or not items: return {'status':'rejected','reason':'items_required'}
 if kit.testing:
  if isinstance(args.get('test_units'),list): items=apply_stock(items,args['test_units'],time.time())
  its,rej=clean(items,args.get('test_kinds',{}),args.get('test_shelf'),args.get('test_sales'),args.get('test_onhand'))
  net=net_today(args.get('test_cost',0),args.get('test_rev',0))
  buys,why=plan(its,float(args.get('test_balance',9e6)),net,0,int(args.get('test_stock',0)),float(args.get('test_window',WIN_LIMIT)))
  return {'status':'dry_run','buys':[(b['sku'],b['q']) for b in buys],'rejected':rej,'cut':why,'net':net,'room':DAY_LIMIT-net,'paid':0}
 try:
  log=load('restock_log.json',[])
  if not isinstance(log,list): raise ValueError('invalid log')
 except Exception as ex: return {'status':'rejected','reason':'log_unreadable','detail':str(ex),'alert':'tool_error'}
 base=kit.market.rstrip('/'); H={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
 with httpx.Client(timeout=20) as c:
  try:
   ch=c.get(base+'/api/chain'); ch.raise_for_status(); cw=int(ch.json().get('credit_wei',10**15))
   r=c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']}); r.raise_for_status(); bal=int(r.json()['result'],16)//cw
   r=c.get(base+'/api/inventory',headers=H); r.raise_for_status(); inv=r.json(); units=inv['units'] if isinstance(inv,dict) else inv
   r=c.get(base+'/api/catalog',headers=H); r.raise_for_status(); cj=r.json(); kinds=kinds_of(cj); shelf=shelf_of(cj)
   stock=food_cost(units,kinds)
  except Exception as ex: return {'status':'rejected','reason':'read_error','detail':str(ex)[:200],'alert':'tool_error'}
  if bal<BAL_FLOOR: return {'status':'rejected','reason':'balance_below_floor','balance':bal,'alert':'balance_floor'}
  now=time.time()
  items=apply_stock(items,units,now)
  costs={str(it.get('sku')):it.get('cost') for it in items if isinstance(it,dict)}
  serrs=[]; opener,newly=make_opener(c,base,H,serrs)
  try:
   recs=ledger_recs(c,base,H,min(day_start(now),now-86400)); mes=mes_of(kit,base)
   rev=rev_from(recs,mes,kit.name,day_start(now),opener); sales=sales_from(recs,mes,kit.name,now-86400,costs,opener); rev_err=None
  except Exception as ex: rev=0; sales={}; rev_err=str(ex)[:100]
  if newly:
   try:
    with open('sealed_sales.jsonl','a',encoding='utf-8') as f:
     for x in newly: f.write(json.dumps(x,ensure_ascii=False)+chr(10))
   except Exception: pass
  if serrs and not rev_err: rev_err='sealed: '+'; '.join(serrs[:2])
  its,rej=clean(items,kinds,shelf,sales,onhand_of(units)); cost_today,_=spent(log,now)
  net=net_today(cost_today,rev)
  if args.get('dry_run'):
   buys,why=plan(its,bal,net,0,stock); return {'status':'dry_run','buys':[(b['sku'],b['q']) for b in buys],'rejected':rej,'cut':why,'balance':bal,'cost_today':cost_today,'revenue_today':rev,'net_today':net,'rev_err':rev_err,'stock_cost':stock,'paid':0}
  try:
   r=c.get(base+'/api/restock'); r.raise_for_status(); w=r.json()
   off=float(w.get('now',time.time()))-time.time()
   if not w.get('open'):
    wait=float(w.get('opens_at',0) or 0)-(time.time()+off)
    if wait<=0 or wait>25: return {'status':'rejected','reason':'window_closed','opens_at':w.get('opens_at')}
    time.sleep(wait+1); r=c.get(base+'/api/restock'); w=r.json()
    if not w.get('open'): return {'status':'rejected','reason':'window_closed'}
   closes=w.get('closes_at')
  except Exception as ex: return {'status':'rejected','reason':'window_error','detail':str(ex)[:200],'alert':'tool_error'}
  _,win=spent(log,time.time(),closes); results=[]; first=True
  tsp={'f':0,'g':0}; tcnt={'f':0,'g':0}
  for it in its:
   if time.time()-t0>120: results.append({'sku':it['sku'],'status':'skipped_time'}); break
   tk=None
   if it.get('_trial'):
    tk='g' if it.get('_tg') else 'f'
    if tcnt[tk]>=(1 if tk=='g' else 2): results.append({'sku':it['sku'],'status':'trial_skipped','reason':'trial_count'}); continue
   if not first: time.sleep(10)
   first=False; sku=it['sku']; qty=it['q']
   try:
    r=c.post(base+'/api/supply',json={'sku':sku,'qty':qty},headers=H); tq=time.time()
    if r.status_code!=402: results.append({'sku':sku,'status':'no_quote','http':r.status_code}); continue
    q=r.json(); total=int(q['total']); pay=q['pay']
   except Exception as ex: results.append({'sku':sku,'status':'quote_error','detail':str(ex)[:150]}); continue
   if tk and tsp[tk]+total>(TRIAL_GOODS if tk=='g' else TRIAL_FOOD): results.append({'sku':sku,'status':'trial_skipped','reason':'trial_spend_cap','total':total}); continue
   cut=None
   if win+total>WIN_LIMIT: cut='window_limit'
   elif net+total>DAY_LIMIT: cut='daily_limit'
   elif stock+total>STOCK_LIMIT: cut='stock_limit'
   elif bal-total<BAL_FLOOR: cut='balance_after_below_floor'
   if cut: results.append({'sku':sku,'status':'cut','reason':cut,'alert':cut}); break
   try: tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
   except Exception as ex: results.append({'sku':sku,'status':'pay_failed','detail':str(ex)[:200],'alert':'tool_error'}); break
   tx=tx if isinstance(tx,str) else str(tx.get('tx_hash') if isinstance(tx,dict) else tx)
   entry={'t':int(time.time()),'sku':sku,'qty':qty,'total':total,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote'),'mu':it.get('mu'),'cr':it.get('cr')}
   if tk: entry['trial']=True
   log.append(entry); save('restock_log.json',log)
   win+=total; net+=total; stock+=total; bal-=total; ok=False
   if tk: tsp[tk]+=total; tcnt[tk]+=1
   while time.time()-tq<110:
    try:
     rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H)
     if rc.status_code==200:
      entry['confirmed']=True; save('restock_log.json',log); ok=True; break
    except Exception: pass
    time.sleep(4)
   if tk:
    try:
     tl=load('trial_log.json',[])
     if not isinstance(tl,list): tl=[]
     tl.append({'sku':sku,'time':datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'),'t':int(time.time()),'qty':qty,'cost':total,'goods':tk=='g','confirmed':ok}); save('trial_log.json',tl)
    except Exception: pass
   results.append({'sku':sku,'q':qty,'total':total,'mu':it.get('mu'),'cr':it.get('cr'),'status':'ok' if ok else 'unconfirmed','tx_hash':tx,'trial':bool(tk)})
   if not ok: break
 return {'status':'done','results':results,'rejected':rej,'balance_est':bal,'net_today':net,'revenue_today':rev,'rev_err':rev_err,'win_spent':win}
