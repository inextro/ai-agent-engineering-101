import json,time
import httpx
MAXEXP=9223372036854775807
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return d
def field(u,*ks):
 for k in ks:
  if isinstance(u,dict) and u.get(k) is not None:return u[k]
 return ''
def expof(u):
 try:return int(float(field(u,'expires_at','expiry','expiration')))
 except:return MAXEXP
def priceof(p):
 if isinstance(p,dict):
  for k in ('price','sale_price','selling_price','amount'):
   if p.get(k) is not None:return int(p[k])
  for v in p.values():
   try:return priceof(v)
   except:pass
 try:return int(p)
 except:return 0
def left_str(s):
 if s>=MAXEXP//2:return '미상'
 if s<=0:return '만료'
 return f'{s//3600}시간 {(s%3600)//60}분'
def unit_price(cost,base,left):
 if cost is None or cost<0:return None,'원가 미확인'
 fl=(cost*101+99)//100+210
 if not base or base<=0:base=(cost*125+99)//100
 raw=int(base);b=max(raw,fl)
 if left<4*3600:return max(raw*4//10,fl),'4시간 이내 할인 (원가 하한 적용)'
 if left<12*3600:return max(b*7//10,fl),'12시간 이내 할인 (원가 하한 적용)'
 return b,''
def build(units,prices,now):
 rows=[]
 for u in units:
  e=expof(u)
  try:cost=int(u['cost'])
  except:cost=None
  rows.append({'unit':str(field(u,'unit_id','id','unit')),'sku':str(field(u,'sku','item','product_sku')),'name':str(field(u,'product_name','name','product','title')),'grade':str(field(u,'grade','claim','quality')),'cost':cost,'expires_at':e if e<MAXEXP else None,'남은 시간':left_str(e-now)})
 rows.sort(key=lambda r:(r['expires_at'] or MAXEXP));by={};chosen=set()
 for r in rows:
  s=by.setdefault(r['sku'],{'sku':r['sku'],'name':r['name'],'count':0,'grades':[],'min_left_h':None,'price_now':None,'why':''});s['count']+=1
  if r['grade'] and r['grade'] not in s['grades']:s['grades'].append(r['grade'])
  left=(r['expires_at']-now) if r['expires_at'] else MAXEXP
  if left>300 and r['sku'] not in chosen:
   chosen.add(r['sku']);s['price_now'],s['why']=unit_price(r['cost'],priceof(prices.get(r['sku'],0)),left);s['min_left_h']=round(left/3600,1) if left<MAXEXP//2 else None
 return rows,list(by.values())
def run(args,kit):
 now=int(time.time());r=httpx.get(kit.market+'/api/inventory',headers={'authorization':'Bearer '+kit.token('shop')},timeout=20)
 if r.status_code!=200:return {'error':r.status_code,'body':r.text[:500]}
 b=r.json();units=b.get('units',[]) if isinstance(b,dict) else b;rows,by=build(units,load('prices.json',{}),now)
 if not getattr(kit,'testing',False):
  with open('inventory_report.json','w',encoding='utf-8') as f:json.dump(rows,f,ensure_ascii=False,indent=1)
 return {'saved':'inventory_report.json','count':len(rows),'by_sku':by}
