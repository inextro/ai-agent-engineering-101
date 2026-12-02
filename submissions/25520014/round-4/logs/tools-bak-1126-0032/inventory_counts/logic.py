import httpx
from collections import defaultdict

def run(args, kit):
    r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=15)
    body=r.json(); d=defaultdict(list)
    for u in body.get('units',[]):
        if u.get('sku'): d[u['sku']].append(u)
    return {'counts':[{'sku':k,'name':v[0].get('name',''),'qty':len(v)} for k,v in d.items()], 'total':sum(len(v) for v in d.values())}
