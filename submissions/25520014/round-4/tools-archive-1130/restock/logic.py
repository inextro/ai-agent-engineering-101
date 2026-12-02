import httpx, json, time, math
from datetime import datetime, timezone, timedelta
ALLOWED={'Gab7c8b3d','G02f9f99c','G159be1f8','G5c96ee78','G35745411','G00b8acf0','Gdd41552f','G1f5bc355','G36ca7485'}
DAY_LIMIT=100000; WIN_LIMIT=50000; STOCK_LIMIT=250000; BAL_FLOOR=4500000; DAY_CUTOFF=1795597200
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f: return json.load(f)
 except FileNotFoundError: return d

def save(p,o):
 with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False)
def day(ts): return datetime.fromtimestamp(float(ts),KST).strftime('%Y-%m-%d')
def spent(log,now,closes=None):
 today=window=0
 for e in log:
  if not isinstance(e,dict) or not (e.get('tx_hash') or e.get('tx') or e.get('paid')): continue
  t=float(e.get('t',0)); amount=int(e.get('total') or e.get('paid_total') or 0)
  if t>=DAY_CUTOFF and day(t)==day(now): today+=amount
  if closes is not None and e.get('window_closes') is not None and abs(float(e['window_closes'])-float(closes))<1: window+=amount
 return today,window
def eligible(sku,qty,sold,log,units):
 have=sum(1 for u in units if isinstance(u,dict) and u.get('sku')==sku)
 first=have==0 and not any(isinstance(e,dict) and e.get('sku')==sku for e in log)
 if not first and qty>sold: return have,first,'qty_exceeds_units_sold'
 if have>=2: return have,first,'already_have_2_or_more'
 return have,first,None
def run(args,kit):
 t0=time.time(); sku=str(args.get('sku','')).strip()
 if args.get('keyword') or args.get('items'): return {'status':'rejected','reason':'keyword_or_items_not_allowed_use_exact_sku'}
 if sku not in ALLOWED: return {'status':'rejected','reason':'sku_not_allowed'}
 try: qty=int(args.get('qty',0)); sold=int(args.get('sold_since_last')); med=float(args.get('median_6h')); n=int(args.get('settles_6h'))
 except Exception: return {'status':'rejected','reason':'invalid_arguments'}
 if qty<1 or qty>3: return {'status':'rejected','reason':'qty_must_be_1_to_3'}
 if n<3 or not math.isfinite(med) or med<=0: return {'status':'rejected','reason':'invalid_market_data'}
 if kit.testing:
  log=args.get('test_log',[]); units=args.get('test_units',[]); have,first,err=eligible(sku,qty,sold,log,units)
  if err: return {'status':'rejected','reason':err}
  sp,_=spent(log,float(args.get('test_now') or time.time()))
  return {'status':'dry_run','first':first,'have':have,'spent_today':sp}
 try:
  log=load('restock_log.json',[])
  if not isinstance(log,list): raise ValueError('invalid log')
 except Exception as ex: return {'status':'rejected','reason':'log_unreadable','detail':str(ex),'alert':'tool_error'}
 base=kit.market.rstrip('/'); H={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
 with httpx.Client(timeout=20) as c:
  try:
   ch=c.get(base+'/api/chain'); ch.raise_for_status(); cw=int(ch.json().get('credit_wei',10**15))
   r=c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']}); r.raise_for_status(); bal=int(r.json()['result'],16)//cw
  except Exception as ex: return {'status':'rejected','reason':'balance_unreadable','detail':str(ex)[:200],'alert':'tool_error'}
  if bal<BAL_FLOOR: return {'status':'rejected','reason':'balance_below_floor','balance':bal,'alert':'balance_floor'}
  today,_=spent(log,time.time())
  if today>=DAY_LIMIT: return {'status':'rejected','reason':'daily_limit_reached','spent_today':today,'alert':'daily_limit'}
  try:
   r=c.get(base+'/api/inventory',headers=H); r.raise_for_status(); inv=r.json(); units=inv['units'] if isinstance(inv,dict) else inv
   if not isinstance(units,list): raise ValueError('invalid units')
   have,first,err=eligible(sku,qty,sold,log,units); stock=sum(int(u.get('cost') or 0) for u in units)
  except Exception as ex: return {'status':'rejected','reason':'inventory_unreadable','detail':str(ex)[:200],'alert':'tool_error'}
  if err: return {'status':'rejected','reason':err,'have':have}
  if args.get('dry_run'): return {'status':'dry_run','first':first,'have':have,'balance':bal,'spent_today':today,'stock_cost':stock}
  try:
   r=c.get(base+'/api/restock'); r.raise_for_status(); w=r.json()
   off=float(w.get('now',time.time()))-time.time()
   if not w.get('open'):
    wait=float(w.get('opens_at',0) or 0)-(time.time()+off)
    if wait<=0 or wait>25: return {'status':'rejected','reason':'window_closed','opens_at':w.get('opens_at'),'wait_s':int(max(wait,0))}
    time.sleep(wait+1); r=c.get(base+'/api/restock'); r.raise_for_status(); w=r.json()
    if not w.get('open'): return {'status':'rejected','reason':'window_closed','opens_at':w.get('opens_at')}
   closes=w.get('closes_at'); today,win=spent(log,time.time(),closes)
   r=c.post(base+'/api/supply',json={'sku':sku,'qty':qty},headers=H); tq=time.time()
   if r.status_code!=402: return {'status':'rejected','reason':'no_quote','http':r.status_code,'body':r.text[:300]}
   q=r.json(); total=int(q['total']); pay=q['pay']; unit=total/qty; costs=[int(u['cost']) for u in (q.get('units') or []) if u.get('cost') is not None]
  except Exception as ex: return {'status':'rejected','reason':'quote_or_window_error','detail':str(ex)[:200],'alert':'tool_error'}
  info={'quote_total':total,'unit':round(unit),'median':med,'balance':bal,'spent_today':today,'win_spent':win,'stock_cost':stock,'first':first}
  if med*.99-210-unit<unit*.10: return dict(info,status='rejected',reason='margin_below_10pct')
  if win+total>WIN_LIMIT: return dict(info,status='rejected',reason='window_limit',alert='window_limit')
  if today+total>DAY_LIMIT: return dict(info,status='rejected',reason='daily_limit_would_exceed',alert='daily_limit')
  if stock+total>STOCK_LIMIT: return dict(info,status='rejected',reason='stock_limit',alert='stock_limit')
  if bal-total<BAL_FLOOR: return dict(info,status='rejected',reason='balance_after_below_floor',alert='balance_floor')
  if time.time()-tq>60: return dict(info,status='rejected',reason='quote_too_old_not_paid')
  try: tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
  except Exception as ex: return dict(info,status='error',reason='pay_failed',detail=str(ex)[:300],alert='tool_error')
  tx=tx if isinstance(tx,str) else str(tx.get('tx_hash') if isinstance(tx,dict) else tx)
  entry={'t':int(time.time()),'sku':sku,'qty':qty,'total':total,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote')}
  try: log.append(entry); save('restock_log.json',log)
  except Exception as ex: logerror=str(ex)
  else: logerror=None
  last=None
  while time.time()-tq<110 and time.time()-t0<165:
   try:
    rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H); last=(rc.status_code,rc.text[:300])
    if rc.status_code==200:
     res=rc.json(); got=res.get('units',[]) if isinstance(res,dict) else []; entry.update(confirmed=True,units=[u.get('unit') for u in got if isinstance(u,dict)]); save('restock_log.json',log)
     prices=load('prices.json',{}); prices=prices if isinstance(prices,dict) else {}
     if sku not in prices: prices[sku]=int(max(round(med*.95),math.ceil((max(costs) if costs else unit)*1.01+210))); save('prices.json',prices)
     return dict(info,status='ok',tx_hash=tx,units=got,price_set=prices.get(sku),log_error=logerror)
   except Exception as ex: last=('exc',str(ex)[:200])
   time.sleep(4)
  return dict(info,status='unconfirmed',tx_hash=tx,last=str(last)[:400],alert='paid_not_confirmed')
