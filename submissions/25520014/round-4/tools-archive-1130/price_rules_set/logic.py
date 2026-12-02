import json
SK=['G159be1f8','G0746760c','Gab7c8b3d','G3c4127d8','G08f8a849','G0467ce40','Gee21123c','G02f9f99c']
def default():
 return {'food_default':0.95,'food_grade_c':0.90,'sku':{s:{'mult':1.08,'until':'2026-11-29T05:52:00+09:00','why':'할일30 +8% 6h'} for s in SK}}
def run(args,kit):
 rules=args.get('rules') or default()
 if not kit.testing:
  with open('price_rules.json','w',encoding='utf-8') as f:json.dump(rules,f,ensure_ascii=False,indent=1)
 return {'written':not kit.testing,'rules':rules}
