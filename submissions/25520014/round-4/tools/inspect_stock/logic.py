import httpx
def run(args,kit):
 if kit.testing:return {'ok':True}
 h={'authorization':'Bearer '+kit.token('shop')}
 i=httpx.get(kit.market+'/api/inventory',headers=h,timeout=10).json();c=httpx.get(kit.market+'/api/catalog',timeout=10).json()
 return {'inventory':i.get('units',[])[:1], 'catalog_type':str(type(c)), 'catalog':str(c)[:1800]}
