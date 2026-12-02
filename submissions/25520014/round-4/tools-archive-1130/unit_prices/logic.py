import httpx,json,time,math

def price(b,u,now):
 cost=int(u['cost']); kind=str(u.get('kind','')).lower()
 if kind=='goods':
  supplied=int(u.get('supplied_at') or now)
  storage=math.ceil(cost*0.005*max(0,now-supplied)/3600)
  return max(b,(cost*101+99)//100+210+storage)
 if kind not in ('food',''): raise ValueError('unknown kind')
 exp=u.get('expires_at'); left=float(exp)-now if exp is not None else float('inf')
 if left<14400:return max(b*4//10,b//100+211)
 floor=(cost*105+99)//100+210
 adjusted=max(b,floor)
 if left<43200:return max(adjusted*7//10,floor)
 return adjusted

def run(args,kit):
 sku=args['sku']
 if kit.testing and 'units' in args:
  units=args['units'];prices=args.get('prices',{});now=args['now']
 else:
  r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20);r.raise_for_status()
  units=r.json()['units'];now=time.time()
  try:
   with open('prices.json',encoding='utf8') as f:prices=json.load(f)
  except FileNotFoundError:prices={}
 b=prices.get(sku)
 if isinstance(b,dict):b=b.get('price')
 try:b=int(b)
 except (TypeError,ValueError):b=None
 out=[]
 for u in units:
  if u['sku']!=sku:continue
  cost=int(u['cost']);bb=b if b and b>0 else (cost*125+99)//100
  exp=u.get('expires_at');left=None if exp is None else float(exp)-now
  out.append({'unit':u.get('unit'),'grade':u['grade'],'cost':cost,'expiry':exp,'left_h':None if left is None else round(left/3600,2),'price':price(bb,u,now)})
 return {'base':b,'base_src':'prices.json' if b and b>0 else 'cost125','units':out}
