import json,time
from datetime import datetime,timezone
KEYS=('price','sale_price','selling_price','amount')
def load(p,d):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except Exception:return d
def getp(v):
 if isinstance(v,dict):
  for k in KEYS:
   if v.get(k) is not None:
    try:return int(v[k])
    except Exception:return None
  return None
 try:return int(v)
 except Exception:return None
def setp(v,new):
 if isinstance(v,dict):
  v=dict(v)
  for k in KEYS:
   if k in v:
    v[k]=new;return v
  v['price']=new;return v
 return new
def apply(prices,changes,now):
 prices=dict(prices or {});log=[]
 iso=datetime.fromtimestamp(now,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
 for c in changes:
  sku=str(c['sku']).strip();new=int(c['price'])
  if not sku or new<=0:raise ValueError('bad change '+json.dumps(c,ensure_ascii=False))
  old=getp(prices.get(sku))
  prices[sku]=setp(prices.get(sku),new)
  log.append({'time':iso,'ts':now,'sku':sku,'old':old,'new':new,'reason':str(c.get('reason',''))})
 return prices,log
def run(args,kit):
 changes=args.get('changes') or []
 if not isinstance(changes,list) or not changes:return {'error':'changes 목록이 필요합니다'}
 now=int(time.time())
 prices=load('prices.json',{})
 if not isinstance(prices,dict):return {'error':'prices.json 형식이 dict가 아닙니다'}
 try:newp,log=apply(prices,changes,now)
 except Exception as e:return {'error':str(e)}
 if not args.get('dry_run') and not getattr(kit,'testing',False):
  with open('prices.json','w',encoding='utf-8') as f:json.dump(newp,f,ensure_ascii=False,indent=1)
  pl=load('price_log.json',[])
  if not isinstance(pl,list):pl=[pl]
  pl.extend(log)
  with open('price_log.json','w',encoding='utf-8') as f:
   f.write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False) for x in pl)+'\n]\n')
 return {'changed':[{'sku':x['sku'],'old':x['old'],'new':x['new']} for x in log],'log':log,'dry_run':bool(args.get('dry_run')),'prices':newp}
