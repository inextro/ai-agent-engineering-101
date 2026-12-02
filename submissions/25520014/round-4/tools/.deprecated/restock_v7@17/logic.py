import httpx, json, time
from datetime import datetime, timezone, timedelta
KST=timezone(timedelta(hours=9))
DAY_LIMIT=150000; WIN_LIMIT=100000; STOCK_LIMIT=250000; BAL_FLOOR=3000000; MAXQ=6
def load(p):
 try:
  with open(p,encoding='utf-8') as f: return json.load(f)
 except FileNotFoundError: return []
def save(p,o):
 with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False)
def day_start(now): return datetime.fromtimestamp(float(now),KST).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
def cat_maps(cj):
 lst=cj
 if isinstance(cj,dict): lst=cj.get('items') or cj.get('skus') or cj.get('catalog') or []
 if isinstance(lst,dict): lst=[dict(v,sku=k) if isinstance(v,dict) else {'sku':k} for k,v in lst.items()]
 if not isinstance(lst,list): lst=[]
 kinds={}; shelf={}
 for e in lst:
  if isinstance(e,dict) and e.get('sku'):
   kinds[e['sku']]=e.get('kind')
   if e.get('shelf_hours') is not None: shelf[e['sku']]=e['shelf_hours']
 return kinds,shelf
def clean(items,kinds,shelf):
 out=[]; rej=[]
 for it in items if isinstance(items,list) else []:
  try: sku=str(it['sku']).strip(); q=int(it['q']); cost=float(it['cost']); price=float(it['price'])
  except Exception: rej.append({'item':str(it)[:60],'reason':'invalid_item'}); continue
  if q<1: rej.append({'sku':sku,'reason':'q_zero'}); continue
  if kinds.get(sku)!='food': rej.append({'sku':sku,'reason':'not_food'}); continue
  sh=shelf.get(sku, it.get('shelf_hours'))
  try: sh=float(sh) if sh is not None else None
  except Exception: sh=None
  try: rk=int(it.get('rank')) if it.get('rank') is not None else None
  except Exception: rk=None
  if sh is not None and sh<=48:
   if rk is None or rk>10: rej.append({'sku':sku,'reason':'short_shelf'}); continue
   q=min(q,1)
  if price*0.99-210-cost < 0.05*price: rej.append({'sku':sku,'reason':'margin'}); continue
  out.append(dict(it,sku=sku,q=min(q,MAXQ),cost=cost,price=price))
 return out,rej
def plan(its,bal,day,win,stock):
 buys=[]; why=None
 for it in its:
  tot=int(round(it['cost']*it['q']))
  if bal-tot<BAL_FLOOR: why='balance_after_below_floor'; break
  if win+tot>WIN_LIMIT: why='window_limit'; break
  if day+tot>DAY_LIMIT: why='daily_limit'; break
  if stock+tot>STOCK_LIMIT: why='stock_limit'; break
  win+=tot; day+=tot; stock+=tot; bal-=tot; buys.append(it)
 return buys,why
def run(args,kit):
 items=args.get('items')
 if not isinstance(items,list) or not items: return {'status':'rejected','reason':'items_required'}
 if kit.testing:
  its,rej=clean(items,args.get('test_kinds',{}),args.get('test_shelf',{}))
  buys,why=plan(its,float(args.get('test_balance',9e6)),float(args.get('test_day',0)),float(args.get('test_win',0)),float(args.get('test_stock',0)))
  return {'status':'dry_run','buys':[(b['sku'],b['q']) for b in buys],'rejected':rej,'cut':why,'paid':0}
 base=kit.market.rstrip('/'); H={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
 try:
  log=load('restock_log.json')
  if not isinstance(log,list): raise ValueError('invalid log')
 except Exception as ex: return {'status':'rejected','reason':'log_unreadable','detail':str(ex)[:120],'alert':'tool_error'}
 with httpx.Client(timeout=20) as c:
  try:
   cw=int(c.get(base+'/api/chain').json().get('credit_wei',10**15))
   r=c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']}); r.raise_for_status()
   bal=int(r.json()['result'],16)//cw
   inv=c.get(base+'/api/inventory',headers=H); inv.raise_for_status(); inv=inv.json()
   units=inv['units'] if isinstance(inv,dict) else inv
   cat=c.get(base+'/api/catalog',headers=H); cat.raise_for_status()
   kinds,shelf=cat_maps(cat.json())
  except Exception as ex: return {'status':'rejected','reason':'read_error','detail':str(ex)[:200],'alert':'tool_error'}
  if bal<BAL_FLOOR: return {'status':'rejected','reason':'balance_below_floor','balance':bal,'alert':'balance_floor'}
  stock=sum(int(float(u.get('cost') or 0)) for u in (units if isinstance(units,list) else []) if isinstance(u,dict) and kinds.get(str(u.get('sku')))=='food')
  try: w=c.get(base+'/api/restock').json()
  except Exception as ex: return {'status':'rejected','reason':'window_error','detail':str(ex)[:200],'alert':'tool_error'}
  if not w.get('open'): return {'status':'rejected','reason':'window_closed','opens_at':w.get('opens_at')}
  closes=w.get('closes_at'); now=time.time(); ds=day_start(now)
  day=sum(int(e.get('total') or 0) for e in log if isinstance(e,dict) and e.get('tx_hash') and float(e.get('t',0))>=ds)
  win=sum(int(e.get('total') or 0) for e in log if isinstance(e,dict) and e.get('tx_hash') and e.get('window_closes') is not None and abs(float(e['window_closes'])-float(closes))<1)
  its,rej=clean(items,kinds,shelf)
  buys,why=plan(its,bal,day,win,stock)
  if args.get('dry_run'): return {'status':'dry_run','buys':[(b['sku'],b['q']) for b in buys],'rejected':rej,'cut':why,'balance':bal,'day_spent':day,'win_spent':win,'stock_cost':stock,'paid':0}
  results=[]
  for it in buys:
   sku=it['sku']; qty=it['q']
   if time.time()-now>120: results.append({'sku':sku,'status':'skipped_time'}); break
   try:
    r=c.post(base+'/api/supply',json={'sku':sku,'qty':qty},headers=H); tq=time.time()
    if r.status_code!=402: results.append({'sku':sku,'status':'no_quote','http':r.status_code}); continue
    q=r.json(); total=int(q['total']); pay=q['pay']
    if q.get('qty') is not None and int(q['qty'])!=qty: results.append({'sku':sku,'status':'qty_mismatch','asked':qty,'quoted':q.get('qty')}); continue
   except Exception as ex: results.append({'sku':sku,'status':'quote_error','detail':str(ex)[:150]}); continue
   cut=None
   if win+total>WIN_LIMIT: cut='window_limit'
   elif day+total>DAY_LIMIT: cut='daily_limit'
   elif stock+total>STOCK_LIMIT: cut='stock_limit'
   elif bal-total<BAL_FLOOR: cut='balance_after_below_floor'
   if cut: results.append({'sku':sku,'status':'cut','reason':cut,'alert':cut,'total':total}); break
   try: tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
   except Exception as ex: results.append({'sku':sku,'status':'pay_failed','detail':str(ex)[:200],'alert':'tool_error'}); break
   tx=tx if isinstance(tx,str) else str(tx.get('tx_hash') if isinstance(tx,dict) else tx)
   entry={'t':int(time.time()),'sku':sku,'qty':qty,'total':total,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote')}
   log.append(entry); save('restock_log.json',log)
   win+=total; day+=total; stock+=total; bal-=total
   ok=False
   while time.time()-tq<110:
    try:
     rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H)
     if rc.status_code==200: ok=True; break
    except Exception: pass
    time.sleep(4)
   entry['confirmed']=ok; save('restock_log.json',log)
   results.append({'sku':sku,'q':qty,'total':total,'status':'ok' if ok else 'unconfirmed','tx_hash':tx})
   if not ok: break
  return {'status':'done','results':results,'rejected':rej,'balance_est':bal,'day_spent':day,'win_spent':win}
