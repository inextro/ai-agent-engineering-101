def run(args,kit):
 alerts=[];out={}
 steps=[('demand_collect','demand_collect',{}),('sales_check','sales_check',{}),('price_engine','price_engine',{}),('forum_promo','forum_promo',{}),('next_window','next_window',{})]
 for label,tool,a in steps:
  try:
   r=kit.call(tool,a) if hasattr(kit,'call') else None
   out[label]=r
  except Exception as e:
   alerts.append(label+': '+str(e)[:200])
   out[label]=None
 w=out.get('next_window') or {}
 f=out.get('forum_promo') or {}
 return {'alerts':alerts,'forum':{'posted':f.get('posted'),'wait':f.get('wait')},'window':{'open':w.get('open'),'opens_at_kst':w.get('opens_at_kst')},'max_sleep':w.get('max_sleep',0),'sales':(out.get('sales_check') or {}).get('complete')}
