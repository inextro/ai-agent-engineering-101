import httpx,json,time,os
from datetime import datetime,timezone,timedelta
K=timezone(timedelta(hours=9))
def lim():
 d={'balance_floor':3000000,'food_stock_max':250000,'food_window_max':100000,'food_day_max':150000}
 try:
  x=json.load(open('goods_limits.json',encoding='utf8'))
  for k in d:
   if k in x:d[k]=int(x[k])
 except Exception:pass
 return d
def body(r):
 if r.status_code>=400:raise ValueError('HTTP %s %s'%(r.status_code,r.request.url))
 return r.json()
def balance(c,base,addr):
 cw=int(body(c.get(base+'/api/chain'))['credit_wei'])
 x=body(c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[addr,'latest']}))
 return int(x['result'],16)//cw
def run(a,kit):
 L=lim()
 if kit.testing and 'test_limits' in a:
  x=a['test_limits'];z=L if x.get('has_file',True) else {'balance_floor':3000000,'food_stock_max':250000,'food_window_max':100000,'food_day_max':150000};c=int(x.get('cost',0));return {'balance_allowed':int(x.get('balance',0))-c>=z['balance_floor'],'stock_allowed':int(x.get('stock',0))+c<=z['food_stock_max'],'limits':z}
 if kit.testing and 'test_http' in a:
  try:
   with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(404,request=req,text='not found'))) as c:body(c.get(kit.market+'/api/missing'))
  except Exception as e:return {'error':str(e)}
 if kit.testing and 'test_balance' in a:
  def handler(req):return httpx.Response(200,request=req,json={'credit_wei':'100'} if req.url.path=='/api/chain' else {'result':hex(280000000)})
  with httpx.Client(transport=httpx.MockTransport(handler)) as c:return {'balance':balance(c,kit.market,'0x'+'0'*40)}
 its=a.get('items') or []
 if not its:return {'status':'rejected','reason':'no_items'}
 if kit.testing:return {'status':'done','results':[{'sku':str(x.get('sku')),'status':'dry_run'} for x in its],'limits':L}
 base=kit.market.rstrip('/');H={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'};out=[]
 try:
  with httpx.Client(timeout=20) as c:
   w=body(c.get(base+'/api/restock'))
   if not w.get('open'):return {'status':'rejected','reason':'window_closed'}
   inv=body(c.get(base+'/api/inventory',headers=H));units=inv.get('units',inv) if isinstance(inv,dict) else inv
   bal=balance(c,base,kit.address('shop'))
   stock=sum(int(u.get('cost') or 0) for u in units if u.get('kind')=='food');cl=w['closes_at'];log=[]
   try:log=json.load(open('restock_log.json'))
   except Exception:pass
   win=sum(int(e.get('item_cost',0)) for e in log if e.get('window_closes')==cl);day=sum(int(e.get('item_cost',0)) for e in log if datetime.fromtimestamp(e.get('t',0),K).date()==datetime.now(K).date())
   for it in its:
    sku=str(it.get('sku'));qty=min(6,max(0,int(it.get('qty',0))))
    if not qty:continue
    if bal<=L['balance_floor'] or win>=L['food_window_max'] or day>=L['food_day_max'] or stock>=L['food_stock_max']:out.append({'sku':sku,'status':'rejected','reason':'limit'});continue
    q=None
    for n in range(4):
     r=c.post(base+'/api/supply',json={'sku':sku,'qty':qty},headers=H)
     if r.status_code==429:time.sleep(min(30,float((r.json() if r.content else {}).get('wait',10))+0.5));continue
     if r.status_code==402:q=r.json();break
     body(r)
    if not q:out.append({'sku':sku,'status':'rejected','reason':'quote'});continue
    total=int(q['total']);item=int(q.get('item_cost',total-int(q.get('storage',0))))
    if bal-total<L['balance_floor'] or stock+item>L['food_stock_max'] or win+item>L['food_window_max'] or day+item>L['food_day_max']:out.append({'sku':sku,'status':'rejected','reason':'limit_after_quote'});continue
    if time.time()+115>=float(cl):out.append({'sku':sku,'status':'rejected','reason':'insufficient_confirmation_time'});continue
    tx=kit.pay(q['pay']['to'],int(q['pay']['wei']),q['pay'].get('data','0x'),role='shop');ok=False
    for _ in range(29):
     z=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H)
     if z.status_code==200:ok=True;break
     time.sleep(4)
    if ok:
     e={'t':int(time.time()),'sku':sku,'qty':qty,'total':total,'item_cost':item,'storage':int(q.get('storage',0)),'tx_hash':tx,'window_closes':cl};log.append(e);json.dump(log,open('restock_log.json','w'));bal-=total;stock+=item;win+=item;day+=item;out.append({'sku':sku,'status':'ok','qty':qty,'total':total})
    else:out.append({'sku':sku,'status':'unconfirmed','tx_hash':tx,'alert':'paid_not_confirmed'})
  return {'status':'done','results':out}
 except Exception as e:return {'status':'rejected','reason':'tool_error','detail':str(e)[:200],'alert':'tool_error'}
