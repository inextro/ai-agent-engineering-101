import httpx,json,time

def price(b,cost,left):
 floor=(cost*101+99)//100+210
 if left is None:return max(b,floor)
 if left<14400:return max(b*4//10,b//100+211)
 if left<43200:return max(max(b,floor)*7//10,floor)
 return max(b,floor)

def run(args,kit):
 sku=args['sku']
 if kit.testing and 'units' in args:
  units=args['units'];prices=args.get('prices',{});now=args['now']
 else:
  r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20);r.raise_for_status()
  units=r.json()['units'];now=time.time()
  try:
   with open('prices.json',encoding='utf8') as f:prices=json.load(f)
  except Exception:prices={}
 b=prices.get(sku);src='prices.json'
 if isinstance(b,dict):
  b=b.get('price')
 try:b=int(b)
 except Exception:b=None
 out=[]
 for u in units:
  if u['sku']!=sku:continue
  cost=int(u['cost']);bb=b
  if bb is None or bb<=0:
   bb=(cost*125+99)//100;src='cost125'
  exp=u.get('expires_at')
  left=None if exp is None else exp-now
  out.append({'unit':u.get('unit'),'grade':u['grade'],'cost':cost,'expiry':exp,'left_h':None if left is None else round(left/3600,2),'price':price(bb,cost,left)})
 return {'base':b,'base_src':src,'units':out}
