import httpx,json,time,os
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except Exception:return d
def save(p,o):
 with open(p,'w',encoding='utf-8') as f:json.dump(o,f,ensure_ascii=False)
def run(args,kit):
 T=kit.testing;today=datetime.now(KST).strftime('%Y-%m-%d');base=kit.market.rstrip('/')
 plan=args.get('test_plan') if T else load('goods_plan.json',None)
 if not isinstance(plan,dict) or not isinstance(plan.get('skus'),dict):return {'ok':False,'reason':'no_plan','payment_attempted':False}
 if not T and time.time()-os.path.getmtime('goods_plan.json')>1800:return {'ok':False,'reason':'plan_stale_run_stock_planner','payment_attempted':False}
 over=(args.get('test_over',{}) if T else load('goods_overrides.json',{})) or {}
 H={} if T else {'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'};c=None if T else httpx.Client(timeout=20)
 try:
  if T:bal=int(args.get('test_bal',5000000));units=args.get('test_units',[]);opened=True;closes=1
  else:
   cw=int(c.get(base+'/api/chain').json()['credit_wei']);bal=int(c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']}).json()['result'],16)//cw
   inv=c.get(base+'/api/inventory',headers=H).json();units=inv['units'] if isinstance(inv,dict) else inv
   w=c.get(base+'/api/restock').json();opened=bool(w.get('open'));closes=w.get('closes_at')
 except Exception as ex:return {'ok':False,'reason':'read_error','detail':str(ex),'payment_attempted':False}
 if not opened:return {'ok':False,'reason':'window_closed','payment_attempted':False}
 eq=bal+sum(int(u.get('cost') or 0) for u in units);e=args.get('test_equity',{}) if T else load('goods_equity.json',{});s=args.get('test_state',{}) if T else load('sales_check_state.json',{})
 if e.get('day')!=today:e={'day':today,'high':eq,'stop':False}
 shared=s.get('eq_day')==today;high=max(int(e.get('high',eq)),int(s.get('eq_high',eq)) if shared else eq,eq)
 stop=bool(e.get('stop')) or (shared and bool(s.get('goods_stop'))) or high-eq>=200000;e={'day':today,'high':high,'stop':stop}
 if not T:
  try:save('goods_equity.json',e)
  except Exception as ex:return {'ok':False,'reason':'equity_save_error','detail':str(ex),'payment_attempted':False}
 if stop:return {'ok':False,'reason':'day_loss_goods_stop','equity':eq,'high':high,'alert':'day_loss','payment_attempted':False}
 gu=[u for u in units if u.get('kind')!='food'];gcost=sum(int(u.get('cost') or 0) for u in gu);log=[] if T else load('goods_log.json',[])
 skus=plan['skus'];want=args.get('sku');cands=sorted([(float(v.get('profit') or 0),k) for k,v in skus.items() if isinstance(v,dict) and int(v.get('buy') or 0)>0 and float(v.get('profit') or 0)>0 and (not want or k==want)],reverse=True)
 refused=[];bought=[];nunits=len(gu)
 def inwin(x):return x.get('tx_hash') and x.get('window_closes') is not None and closes is not None and abs(float(x['window_closes'])-float(closes))<1
 if args.get('dry_run'):return {'ok':True,'dry_run':True,'rows':[{'sku':k,'profit':p,'buy':int(skus[k].get('buy') or 0)} for p,k in cands],'payment_attempted':False}
 for pr,sku in cands:
  v=skus[sku];mx=(over.get(sku) or {}).get('max');already=sum(1 for x in log if inwin(x) and x.get('sku')==sku);n=int(v.get('buy') or 0)-already
  for i in range(max(n,0)):
   if not T and closes is not None and time.time()>=float(closes):refused.append({'sku':sku,'reason':'window_closed'});break
   held=sum(1 for u in gu if u.get('sku')==sku)+sum(1 for b in bought if b['sku']==sku)
   if mx is not None and held>=int(mx):refused.append({'sku':sku,'reason':'override_max'});break
   if nunits>=8:refused.append({'sku':sku,'reason':'max_units'});break
   try:
    if T:
     tqs=args.get('test_quotes');q=tqs.get(sku,'x') if isinstance(tqs,dict) else None
     if q=='x' or q is None:q=args.get('test_quote',{'total':400000,'pay':{'to':'0x'+'0'*40,'wei':1,'data':'0x'},'quote':'q'})
     tq=time.time()
     if q is False:refused.append({'sku':sku,'reason':'no_quote','http':500});break
    else:
     r=c.post(base+'/api/supply',json={'sku':sku,'qty':1},headers=H);tq=time.time()
     if r.status_code!=402:refused.append({'sku':sku,'reason':'no_quote','http':r.status_code});break
     q=r.json()
    total=int(q['total']);storage=int(q.get('storage') or 0);item_cost=total-storage;pay=q['pay']
    if storage<0 or item_cost<0:raise ValueError('invalid storage')
   except Exception as ex:refused.append({'sku':sku,'reason':'quote_error','detail':str(ex)});break
   if bal-total<3000000:refused.append({'sku':sku,'reason':'balance_floor'});break
   if gcost+item_cost>1500000:refused.append({'sku':sku,'reason':'goods_cost_limit'});break
   if float(v.get('price') or 0)*.99-210-item_cost<=0:refused.append({'sku':sku,'reason':'no_profit_at_quote'});break
   if time.time()-tq>=10:refused.append({'sku':sku,'reason':'quote_too_old'});break
   try:tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
   except Exception as ex:return {'ok':False,'reason':'pay_failed','detail':str(ex),'alert':'pay_uncertain','payment_attempted':True,'bought':bought,'refused':refused}
   tx=tx if isinstance(tx,str) else str(tx);ent={'t':int(time.time()),'sku':sku,'total':total,'storage':storage,'item_cost':item_cost,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote')};log.append(ent)
   bal-=total;gcost+=item_cost;nunits+=1
   if T:bought.append({'sku':sku,'total':total,'storage':storage,'item_cost':item_cost,'tx_hash':tx,'confirmed':True});continue
   save('goods_log.json',log);res=None;last=None
   while time.time()-tq<110:
    try:
     rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H);last=(rc.status_code,rc.text[:150])
     if rc.status_code==200:res=rc.json();break
    except Exception as ex:last=('exc',str(ex)[:120])
    time.sleep(4)
   if res is not None:ent['confirmed']=True;save('goods_log.json',log)
   os.makedirs('logs',exist_ok=True)
   with open('logs/ops.log','a',encoding='utf-8') as f:f.write(datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')+' [가전] 구매 %s 원가 %d 보관료 %d 포함 %s tx %s\n'%(sku,item_cost,storage,'확정' if res is not None else '미확정',tx))
   bought.append({'sku':sku,'total':total,'storage':storage,'item_cost':item_cost,'tx_hash':tx,'confirmed':res is not None,'last':str(last)})
 if not bought:return {'ok':False,'reason':'nothing_bought','refused':refused,'payment_attempted':False}
 unc=[b for b in bought if not b['confirmed']]
 return {'ok':not unc,'status':'ok' if not unc else 'unconfirmed','bought':bought,'refused':refused,'sku':bought[0]['sku'],'total':bought[0]['total'],'tx_hash':bought[0]['tx_hash'],'payment_attempted':True,'alert':'paid_not_confirmed' if unc else None}
