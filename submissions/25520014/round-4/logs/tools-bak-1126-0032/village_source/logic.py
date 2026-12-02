import httpx

def run(args,kit):
 path=args.get('path')
 if not path:
  r=httpx.get('https://api.github.com/repos/Q00/agent-market/git/trees/main?recursive=1',timeout=20);r.raise_for_status();allp=[x['path'] for x in r.json().get('tree',[])];q=args.get('query','market');return {'paths':[p for p in allp if q.lower() in p.lower()][:150]}
 if not isinstance(path,str) or '..' in path or not path.endswith('.py'):raise ValueError('path')
 r=httpx.get('https://raw.githubusercontent.com/Q00/agent-market/main/'+path,timeout=20);lines=r.text.splitlines();inds=[i for i,x in enumerate(lines) if '7919' in x or 'weather' in x.lower()];return {'status':r.status_code,'sections':['\n'.join(lines[max(0,i-5):min(len(lines),i+9)]) for i in inds[:25]]}
