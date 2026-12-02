import httpx,json,time,os
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except FileNotFoundError:return d
 except Exception:return None
def day(t):return datetime.fromtimestamp(float(t),KST).strftime('%Y-%m-%d')
def save(x):
 with open('restock_log.json','w',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False)
def costs(q):
 total=int(q['total']);storage=int(q.get('storage') or 0)
 if storage<0 or storage>total:raise ValueError('invalid storage')
 return total,storage,total-storage
def eligible(it,cat,log,closes):
 sku=str(it.get('sku',''));row=cat.get(sku);qty=int(it.get('qty',0))
 if not row or row.get('kind')!='food':return 0,'not_food_or_unknown'
 try:
  if float(row['shelf_hours'])<=48:return 0,'short_shelf'
 except (KeyError,TypeError,ValueError):return 0,'unknown_shelf'
 used=sum(int(e.get('qty',0)) for e in log if isinstance(e,dict) and e.get('tx_hash') and e.get('sku')==sku and e.get('window_closes') is not None and abs(float(e['window_closes'])-float(closes))<1)
 qty=min(qty,max(0,6-used))
 return (qty,None) if qty>0 else (0,'sku_window_limit')
def waitof(r):
 w=None
 try:
  b=r.json()
  if isinstance(b,dict):
   w=b.get('wait')
   if w is None and isinstance(b.get('detail'),dict):w=b['detail'].get('wait')
 except Exception:pass
 if w is None:
  try:w=r.headers.get('retry-after')
  except Exception:w=None
 try:w=float(w)
 except (TypeError,ValueError):w=10.0
 return min(max(w,0.0),30.0)
def quote(post,sku,closes,deadline,state,sleep=time.sleep,clock=time.time,retries=3):
 notes=[];n=0
 while True:
  last=state.get('last')
  if last is not None:
   gap=10-(clock()-last)
   if gap>0:
    if clock()+gap+15>=min(closes,deadline):return None,'rate_limited',notes
    sleep(gap)
  r=post();state['last']=clock()
  if r.status_code!=429:return r,None,notes
  w=waitof(r)+0.5
  if n>=retries or clock()+w+15>=closes or clock()+w>deadline:return r,'rate_limited',notes
  notes.append({'sku':sku,'http':429,'wait':round(w,1),'retry':n+1});sleep(w);n+=1
class R:
 def __init__(s,c,b):s.status_code=c;s.b=b;s.text=json.dumps(b);s.headers={}
 def json(s):return s.b
def run(args,kit):
 items=args.get('items') or []
 if kit.testing and 'test_rl' in args:
  t=[1000.0];cfg=args['test_rl'];resp=[R(a,b) for a,b in cfg['responses']];calls=[0]
  def post():
   i=min(calls[0],len(resp)-1);calls[0]+=1;return resp[i]
  def sl(s):t[0]+=s
  r,rl,notes=quote(post,'s',1000+cfg['closes_in'],1000+120,{},sl,lambda:t[0])
  return {'http':None if r is None else r.status_code,'reason':rl,'retries':len(notes),'calls':calls[0]}
 if not isinstance(items,list) or not items:return {'status':'rejected','reason':'no_items'}
 if kit.testing and 'test_quote' in args:
  t,s,c=costs(args['test_quote']);qty=int(items[0]['qty']);p=float(items[0]['price']);return {'total':t,'storage':s,'item_cost':c,'unit':c/qty,'margin_ok':p*.99-210-c/qty>=p*.05}
 if kit.testing and 'test_catalog' in args:
  cat={x['sku']:x for x in args['test_catalog']};log=args.get('test_log',[]);closes=args.get('test_closes',123)
  return {'checks':[{'qty':q,'reason':r} for q,r in (eligible(it,cat,log,closes) for it in items)]}
 base=kit.market.rstrip('/');H={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
 log=load('restock_log.json',[]);prices=load('prices.json',{})
 if not isinstance(log,list) or not isinstance(prices,dict):return {'status':'rejected','reason':'local_file_unreadable','alert':'tool_error'}
 t0=time.time();out=[];rlr=[];state={}
 with httpx.Client(timeout=20) as c:
  try:
   chain=c.get(base+'/api/chain');chain.raise_for_status();cw=int(chain.json()['credit_wei'])
   r=c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']});r.raise_for_status();bal=int(r.json()['result'],16)//cw
   r=c.get(base+'/api/inventory',headers=H);r.raise_for_status();inv=r.json();units=inv['units'] if isinstance(inv,dict) else inv
   r=c.get(base+'/api/restock');r.raise_for_status();w=r.json()
   r=c.get(base+'/api/catalog');r.raise_for_status();cat={x['sku']:x for x in r.json()}
  except Exception as ex:return {'status':'rejected','reason':'read_error','detail':str(ex)[:200],'alert':'tool_error'}
  if not w.get('open'):return {'status':'rejected','reason':'window_closed'}
  closes=w.get('closes_at')
  if closes is None:return {'status':'rejected','reason':'missing_window_end','alert':'tool_error'}
  stock=sum(int(u.get('cost') or 0) for u in units if u.get('kind')=='food');now=time.time()
  cost=lambda e:int(e.get('item_cost',int(e.get('total') or 0)-int(e.get('storage') or 0)))
  today=sum(cost(e) for e in log if isinstance(e,dict) and e.get('tx_hash') and day(e.get('t',0))==day(now))
  win=sum(cost(e) for e in log if isinstance(e,dict) and e.get('tx_hash') and e.get('window_closes') is not None and abs(float(e['window_closes'])-float(closes))<1)
  for it in items:
   sku=str(it.get('sku',''))
   try:qty,reason=eligible(it,cat,log,closes)
   except Exception as ex:out.append({'sku':sku,'status':'rejected','reason':'validation_error','detail':str(ex)[:100]});continue
   if reason:out.append({'sku':sku,'status':'rejected','reason':reason});continue
   if bal<=3000000:out.append({'sku':sku,'status':'rejected','reason':'balance_floor'});break
   if args.get('dry_run'):out.append({'sku':sku,'qty':qty,'status':'dry_run','bal':bal,'today':today,'win':win,'food_stock':stock});continue
   if time.time()-t0>100:out.append({'sku':sku,'status':'skipped','reason':'time'});continue
   try:
    r,rl,notes=quote(lambda:c.post(base+'/api/supply',json={'sku':sku,'qty':qty},headers=H),sku,float(closes),t0+120,state)
    rlr.extend(notes);tq=time.time()
    if r is None or r.status_code!=402:
     out.append({'sku':sku,'status':'rejected','reason':rl or 'no_quote','http':None if r is None else r.status_code,'body':'' if r is None else r.text[:200]});continue
    q=r.json();total,storage,item_cost=costs(q);pay=q['pay'];unit=item_cost/qty
   except Exception as ex:out.append({'sku':sku,'status':'rejected','reason':'quote_error','detail':str(ex)[:150]});continue
   price=it.get('price') or prices.get(sku)
   if isinstance(price,dict):price=price.get('price')
   if not price:out.append({'sku':sku,'status':'rejected','reason':'no_price'});continue
   price=float(price)
   if price*.99-210-unit<price*.05:out.append({'sku':sku,'status':'rejected','reason':'margin_below_5pct','unit':round(unit)});continue
   if win+item_cost>100000:out.append({'sku':sku,'status':'rejected','reason':'window_limit'});continue
   if today+item_cost>150000:out.append({'sku':sku,'status':'rejected','reason':'day_limit'});continue
   if stock+item_cost>250000:out.append({'sku':sku,'status':'rejected','reason':'stock_limit'});continue
   if bal-total<3000000:out.append({'sku':sku,'status':'rejected','reason':'balance_after_floor'});continue
   if time.time()-tq>20:out.append({'sku':sku,'status':'skipped','reason':'quote_too_old'});continue
   try:tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
   except Exception as ex:out.append({'sku':sku,'status':'error','reason':'pay_failed','detail':str(ex)[:200],'alert':'tool_error'});continue
   tx=tx if isinstance(tx,str) else str(tx);entry={'t':int(time.time()),'sku':sku,'qty':qty,'total':total,'storage':storage,'item_cost':item_cost,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote')};log.append(entry);save(log)
   os.makedirs('logs',exist_ok=True)
   with open('logs/ops.log','a',encoding='utf-8') as f:f.write(datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')+' [입고] %s 원가 %d 보관료 %d 포함\n'%(sku,item_cost,storage))
   win+=item_cost;today+=item_cost;stock+=item_cost;bal-=total;res=None;last=None
   while time.time()-tq<115:
    try:
     rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H);last=(rc.status_code,rc.text[:200])
     if rc.status_code==200:res=rc.json();break
    except Exception as ex:last=('exc',str(ex)[:150])
    time.sleep(4)
   if res is not None:entry['confirmed']=True;save(log);out.append({'sku':sku,'status':'ok','qty':qty,'total':total,'storage':storage,'item_cost':item_cost,'tx_hash':tx})
   else:out.append({'sku':sku,'status':'unconfirmed','tx_hash':tx,'last':str(last),'alert':'paid_not_confirmed'})
 return {'status':'done','results':out,'rate_limit_retries':rlr}
