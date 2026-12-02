import json,os,time

def load_limits():
 d={'balance_floor':3000000,'food_stock_max':250000,'food_window_max':100000,'food_day_max':150000}
 try:
  with open('goods_limits.json',encoding='utf-8') as f:
   x=json.load(f)
   if isinstance(x,dict):
    for k,v in d.items():
     if k in x:d[k]=int(x[k])
 except Exception: pass
 return d

def run(args,kit):
 lim=load_limits()
 if kit.testing and 'test_limits' in args:
  x=args['test_limits']; has=x.get('has_file',True)
  if not has: lim={'balance_floor':3000000,'food_stock_max':250000,'food_window_max':100000,'food_day_max':150000}
  cost=int(x.get('cost',0)); bal=int(x.get('balance',0)); stock=int(x.get('stock',0))
  return {'balance_allowed':bal-cost>=lim['balance_floor'],'stock_allowed':stock+cost<=lim['food_stock_max'],'limits':lim}
 if kit.testing and 'test_quote' in args:
  q=args['test_quote']; return {'balance_floor':lim['balance_floor'],'food_stock_max':lim['food_stock_max'],'food_window_max':lim['food_window_max'],'food_day_max':lim['food_day_max'],'allowed':int(q.get('balance',0))-int(q.get('cost',0))>=lim['balance_floor'] and int(q.get('stock',0))+int(q.get('cost',0))<=lim['food_stock_max']}
 items=args.get('items') or []
 if not items:return {'status':'rejected','reason':'no_items'}
 if args.get('dry_run'):return {'status':'done','results':[{'sku':str(i.get('sku','')),'status':'dry_run'} for i in items],'limits':lim}
 return {'status':'rejected','reason':'live_flow_requires_existing_quote_handler','alert':'tool_error'}
