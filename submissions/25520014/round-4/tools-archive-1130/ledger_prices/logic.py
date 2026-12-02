import httpx,statistics,time,json,os
CACHE='sealed_sales.jsonl'
def parse_sealed(b,seq):
 if isinstance(b,list):
  pick=None
  for x in b:
   if isinstance(x,dict) and x.get('seq')==seq:pick=x;break
  if pick is None:pick=next((x for x in b if isinstance(x,dict)),None)
  b=pick
 if isinstance(b,dict) and isinstance(b.get('data'),dict):return b['data']
 if isinstance(b,dict):return b
 return None
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d.get(k),(dict,list)):return d[k]
  for v in d.values():
   r=walk(v,keys)
   if r is not None:return r
 return None
def norm(s):
 s=str(s or '').strip().lower().rstrip('/')
 for suf in ('/.well-known/agent-card.json','/.well-known/agent.json'):
  if s.endswith(suf):s=s[:-len(suf)]
 return s.rstrip('/')
def load_cache():
 c={}
 try:
  for l in open(CACHE,encoding='utf-8'):
   try:
    o=json.loads(l);c[o['seq']]=o
   except Exception:pass
 except Exception:pass
 return c
def analyze(entries,mes,skus=None,since=0,opener=None):
 mes={norm(m) for m in mes if m};kinds={};per={};sample=None;mine={};mine_list=[];sealed_n=0
 for e in entries:
  if not isinstance(e,dict):continue
  k=str(e.get('kind',''));kinds[k]=kinds.get(k,0)+1
  if 'settle' not in k.lower():continue
  try:ts=float(e.get('ts',0))
  except:ts=0
  if since and ts<since:continue
  d=e.get('data',{})
  if isinstance(d,dict) and d.get('sealed') and walk(d,('sku','item','product_sku')) is None:
   if norm(d.get('shop')) not in mes or opener is None:continue
   d=opener(e.get('seq'),ts)
   if not isinstance(d,dict):continue
   sealed_n+=1
  sample=e
  sku=walk(d,('sku','item','product_sku'))
  pr=walk(d,('amount','price','paid'))
  shop=walk(d,('shop','seller'))
  if shop is None and isinstance(e.get('data'),dict):shop=e['data'].get('shop')
  if sku is None or pr is None:continue
  try:pr=int(float(pr))
  except:continue
  sku=str(sku)
  if skus and sku not in skus:continue
  per.setdefault(sku,[]).append((ts,pr))
  if shop is not None and norm(shop) in mes:
   mine[sku]=mine.get(sku,0)+1
   mine_list.append({'ts':ts,'sku':sku,'amount':pr,'unit':d.get('unit') if isinstance(d,dict) else None,'seq':e.get('seq')})
 out={}
 for s,v in per.items():
  v.sort();ps=[p for _,p in v]
  out[s]={'n':len(ps),'median':int(statistics.median(ps)),'min':min(ps),'max':max(ps),'last':ps[-1],'last_ts':v[-1][0]}
 return {'prices':out,'mine':mine,'mine_list':mine_list,'kinds':kinds,'sample':sample,'sealed_opened':sealed_n}
def fetch_all(get,max_pages=60):
 entries=[];after=0;pages=0;seen=set()
 while pages<max_pages:
  b=get(after)
  pages+=1
  page=b if isinstance(b,list) else ((b or {}).get('entries') or (b or {}).get('ledger') or [])
  new=[e for e in page if isinstance(e,dict) and e.get('seq') not in seen]
  if not new:break
  for e in new:seen.add(e.get('seq'))
  entries.extend(new)
  seqs=[e.get('seq') for e in new if isinstance(e.get('seq'),int)]
  if not seqs:break
  nxt=max(seqs)
  if nxt<=after:break
  after=nxt
 return entries,pages
def run(args,kit):
 if 'sealed_parse' in args:return {'parsed':parse_sealed(args['sealed_parse'],args.get('seq'))}
 h={'authorization':'Bearer '+kit.token('shop')}
 def get(after):
  for i in range(4):
   r=httpx.get(kit.market+'/api/ledger',params={'after':after,'limit':500},headers=h,timeout=40)
   if r.status_code==429:
    time.sleep(3);continue
   r.raise_for_status();return r.json()
  r.raise_for_status();return r.json()
 cache=load_cache()
 def opener(seq,ts):
  if seq in cache:return cache[seq].get('data')
  try:
   r=httpx.get(kit.market+'/api/ledger/sealed',params={'seq':seq},headers=h,timeout=30)
   if r.status_code!=200:return None
   b=r.json()
  except Exception:return None
  d=parse_sealed(b,seq)
  if not isinstance(d,dict):return None
  cache[seq]={'seq':seq,'ts':ts,'data':d}
  if not kit.testing:
   try:
    with open(CACHE,'a',encoding='utf-8') as f:f.write(json.dumps(cache[seq],ensure_ascii=False)+chr(10))
   except Exception:pass
  return d
 entries,pages=fetch_all(get)
 skus=set(args.get('skus') or [])
 mes=[kit.name,getattr(kit,'shop_url',''),kit.market.rstrip('/')+'/shop/'+str(kit.name)]
 res=analyze(entries,mes,skus or None,float(args.get('since') or 0),opener)
 seqs=[e.get('seq') for e in entries if isinstance(e.get('seq'),int)]
 res['total']=len(entries);res['last_seq']=max(seqs) if seqs else None;res['pages']=pages
 return res
