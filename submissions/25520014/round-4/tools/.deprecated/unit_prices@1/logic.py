import httpx,json,time,math

def run(args,kit):
 r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20);r.raise_for_status()
 with open('prices.json',encoding='utf8') as f: prices=json.load(f)
 b=prices[args['sku']];b=int(b.get('price')) if isinstance(b,dict) else int(b);now=time.time();out=[]
 for u in r.json()['units']:
  if u['sku']!=args['sku']:continue
  cost=int(u['cost']);floor=(cost*101+99)//100+210;left=u['expires_at']-now
  p=max(b*4//10,b//100+211) if left<14400 else (max(max(b,floor)*7//10,floor) if left<43200 else max(b,floor))
  out.append({'unit':u['unit'],'grade':u['grade'],'cost':cost,'expiry':u['expires_at'],'price':p})
 return {'base':b,'units':out}
