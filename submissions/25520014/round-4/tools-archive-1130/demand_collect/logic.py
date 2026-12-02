import json,time,os,httpx
P='demand_history.json'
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
def save(s):
 with open(P+'.tmp','w',encoding='utf-8') as f:json.dump(s,f,ensure_ascii=False)
 os.replace(P+'.tmp',P)
def load_cache():
 c={}
 try:
  for l in open(CACHE,encoding='utf-8'):
   try:
    o=json.loads(l);c[o['seq']]=o
   except Exception:pass
 except Exception:pass
 return c
def append_page(s,page,me=None,opener=None):
 if not isinstance(page,list):raise ValueError('ledger page missing')
 for e in page:
  seq=e.get('seq')
  if not isinstance(seq,int) or seq<=s['last_seq']:raise ValueError('nonmonotonic ledger')
  if 'settle' in str(e.get('kind','')).lower():
   d=e.get('data')
   if isinstance(d,dict) and d.get('sealed') and not d.get('sku') and opener is not None and str(d.get('shop'))==me:
    od=opener(seq,e.get('ts'))
    if isinstance(od,dict):
     e=dict(e);e['data']=od
   s['entries'].append(e)
  s['last_seq']=seq
 return len(page)<500
def run(args,kit):
 if 'sealed_parse' in args:return {'parsed':parse_sealed(args['sealed_parse'],args.get('seq'))}
 try:
  with open(P,encoding='utf-8') as f:s=json.load(f)
 except FileNotFoundError:s={'last_seq':0,'entries':[]}
 if not isinstance(s.get('last_seq'),int) or not isinstance(s.get('entries'),list):raise ValueError('invalid demand state')
 h={'authorization':'Bearer '+kit.token('shop')};start=time.time();pages=0;complete=False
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
 with httpx.Client(timeout=20) as c:
  while time.time()-start<120:
   r=c.get(kit.market+'/api/ledger',params={'after':s['last_seq'],'limit':500},headers=h);r.raise_for_status();b=r.json();page=b if isinstance(b,list) else b.get('entries',b.get('ledger'))
   complete=append_page(s,page,kit.name,opener);pages+=1
   if complete:break
 if not kit.testing:save(s)
 return {'last_seq':s['last_seq'],'settlements':len(s['entries']),'pages':pages,'complete':complete}
