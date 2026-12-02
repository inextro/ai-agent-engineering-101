import json,os

def run(args,kit):
 out={}
 for p in ['demand_table.json','demand_history.json','prices.json']:
  try:
   x=json.load(open(p,encoding='utf-8'))
   out[p]={'type':type(x).__name__,'keys':list(x)[:20] if isinstance(x,dict) else None,'length':len(x),'sample':(x[:1] if isinstance(x,list) else {k:(v[:1] if isinstance(v,list) else v) for k,v in list(x.items())[:3]})}
  except Exception as e:out[p]={'error':str(e)}
 return out
