import json,time,os,httpx
P='demand_history.json'
def save(s):
 with open(P+'.tmp','w',encoding='utf-8') as f:json.dump(s,f,ensure_ascii=False)
 os.replace(P+'.tmp',P)
def append_page(s,page):
 if not isinstance(page,list):raise ValueError('ledger page missing')
 for e in page:
  seq=e.get('seq')
  if not isinstance(seq,int) or seq<=s['last_seq']:raise ValueError('nonmonotonic ledger')
  if 'settle' in str(e.get('kind','')).lower():s['entries'].append(e)
  s['last_seq']=seq
 return len(page)<500
def run(args,kit):
 try:
  with open(P,encoding='utf-8') as f:s=json.load(f)
 except FileNotFoundError:s={'last_seq':0,'entries':[]}
 if not isinstance(s.get('last_seq'),int) or not isinstance(s.get('entries'),list):raise ValueError('invalid demand state')
 h={'authorization':'Bearer '+kit.token('shop')};start=time.time();pages=0;complete=False
 with httpx.Client(timeout=20) as c:
  while time.time()-start<120:
   r=c.get(kit.market+'/api/ledger',params={'after':s['last_seq'],'limit':500},headers=h);r.raise_for_status();b=r.json();page=b if isinstance(b,list) else b.get('entries',b.get('ledger'))
   complete=append_page(s,page);pages+=1
   if complete:break
 if not kit.testing:save(s)
 return {'last_seq':s['last_seq'],'settlements':len(s['entries']),'pages':pages,'complete':complete}
