import httpx,statistics
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d.get(k),(dict,list)):return d[k]
  for v in d.values():
   r=walk(v,keys)
   if r is not None:return r
 return None
def analyze(entries,me,skus=None,since=0):
 kinds={};per={};sample=None;mine={}
 for e in entries:
  if not isinstance(e,dict):continue
  k=str(e.get('kind',''));kinds[k]=kinds.get(k,0)+1
  if 'settle' not in k.lower():continue
  try:ts=float(e.get('ts',0))
  except:ts=0
  if since and ts<since:continue
  d=e.get('data',{})
  if sample is None:sample=e
  sku=walk(d,('sku','item','product_sku'))
  pr=walk(d,('price','amount','paid'))
  shop=walk(d,('shop','seller'))
  if sku is None or pr is None:continue
  try:pr=int(float(pr))
  except:continue
  sku=str(sku)
  if skus and sku not in skus:continue
  per.setdefault(sku,[]).append((ts,pr))
  if shop is not None and str(shop)==me:mine[sku]=mine.get(sku,0)+1
 out={}
 for s,v in per.items():
  v.sort();ps=[p for _,p in v]
  out[s]={'n':len(ps),'median':int(statistics.median(ps)),'min':min(ps),'max':max(ps),'last':ps[-1],'last_ts':v[-1][0]}
 return {'prices':out,'mine':mine,'kinds':kinds,'sample':sample}
def run(args,kit):
 r=httpx.get(kit.market+'/api/ledger',headers={'authorization':'Bearer '+kit.token('shop')},timeout=60)
 r.raise_for_status();b=r.json()
 entries=b if isinstance(b,list) else (b.get('entries') or b.get('ledger') or [])
 skus=set(args.get('skus') or [])
 return analyze(entries,kit.name,skus or None,float(args.get('since') or 0))
