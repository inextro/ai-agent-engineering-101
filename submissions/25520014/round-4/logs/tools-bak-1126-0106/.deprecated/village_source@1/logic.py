import httpx

def run(args,kit):
 url='https://raw.githubusercontent.com/Q00/agent-market/main/market/village.py'
 r=httpx.get(url,timeout=15);s=r.text
 lines=s.splitlines(); inds=[i for i,x in enumerate(lines) if '7919' in x or 'weather' in x.lower() or '날씨' in x]
 return {'status':r.status_code,'sections':['\n'.join(lines[max(0,i-4):min(len(lines),i+8)]) for i in inds[:20]]}
