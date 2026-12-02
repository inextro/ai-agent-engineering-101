import httpx,json,os,time
from datetime import datetime,timezone,timedelta
KST=timezone(timedelta(hours=9))
def check(bal,total,cost,held,n,margin):
 if n>=4:return 'goods on hand >= 4'
 if cost<=0 or total<=0 or margin<=0 or bal-total<3000000 or held+cost>1500000:return 'rule 3 check failed'
 return None
def stopped(s,day):return bool(s.get('goods_stop') and (s.get('goods_stop_day') or s.get('day'))==day)
def lock(key,sku):
 try:
  with open('goods_window_lock.json',encoding='utf8') as f:locks=json.load(f)
 except FileNotFoundError:locks={}
 if key in locks:return False
 locks[key]={'sku':sku,'time':time.time()}
 with open('goods_window_lock.json.tmp','w',encoding='utf8') as f:json.dump(locks,f);f.flush();os.fsync(f.fileno())
 os.replace('goods_window_lock.json.tmp','goods_window_lock.json');return True
def run(args,kit):
 sku=args.get('sku');med=args.get('median');dry=args.get('dry_run',True)
 if not sku or not med:return {'ok':False,'error':'sku and median required'}
 try:
  with open('sales_check_state.json',encoding='utf8') as f:st=json.load(f)
 except Exception:return {'ok':False,'reason':'loss state unavailable'}
 if stopped(st,datetime.now(KST).strftime('%Y-%m-%d')):return {'ok':False,'reason':'day_loss_stop'}
 try:
  with open('goods_demand.json',encoding='utf8') as f:d=json.load(f)['skus'][sku]
  if d.get('kind')!='goods' or d.get('sales_6h',0)<2 or float(d.get('median_price_6h') or d['median_price'])!=float(med):return {'ok':False,'reason':'demand or median mismatch'}
 except Exception:return {'ok':False,'reason':'demand unavailable'}
 h={'authorization':'Bearer '+kit.token('shop')};base=kit.market
 with httpx.Client(timeout=40) as c:
  w=c.get(base+'/api/restock',headers=h).json()
  if not w.get('open') or not w.get('opens_at'):return {'ok':False,'reason':'window closed'}
  key=str(w['opens_at'])
  try:
   with open('goods_window_lock.json',encoding='utf8') as f:locks=json.load(f)
  except FileNotFoundError:locks={}
  except Exception:return {'ok':False,'reason':'window lock unreadable'}
  if key in locks:return {'ok':False,'reason':'window already attempted'}
  inv=c.get(base+'/api/inventory',headers=h).json();bal=inv.get('balance',0);goods=[u for u in inv.get('units',[]) if u.get('kind')=='goods'];held=sum(u.get('cost',0) for u in goods)
  if len(goods)>=4:return {'ok':False,'reason':'goods on hand >= 4'}
  r=c.post(base+'/api/supply',headers=h,json={'sku':sku,'qty':1})
  if r.status_code!=402:return {'ok':False,'status':r.status_code,'body':r.text[:500]}
  q=r.json();units=q.get('units') or [];total=q.get('total',0);cost=units[0].get('cost',total) if units else total
  margin=med*.99-210-total-cost*.06;info={'cost':cost,'total':total,'margin':margin,'balance':bal,'held_cost':held,'unit':units[0].get('unit') if units else None}
  why=check(bal,total,cost,held,len(goods),margin)
  if why:return {'ok':False,'reason':why,**info}
  if dry or kit.testing:return {'ok':True,'dry_run':True,**info}
  if not lock(key,sku):return {'ok':False,'reason':'window already attempted'}
  p=q['pay'];tx=kit.pay(p['to'],p['wei'],p.get('data','0x'),role='shop')
  r2=c.post(base+'/api/supply',headers=h,json={'quote':q.get('quote'),'tx_hash':tx})
  return {'ok':r2.status_code==200,'status':r2.status_code,'body':r2.text[:600],**info}
