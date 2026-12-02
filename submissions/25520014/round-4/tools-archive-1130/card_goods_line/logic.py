import json
from pathlib import Path
def run(args,kit):
 p=Path('card.json'); c=json.loads(p.read_text()); d=c.get('description',''); line=args['line']
 if not isinstance(line,str) or not line.startswith('가전 재고:') or ' · 식품' in line: return {'ok':False}
 if not d.startswith('가전 재고:') or ' · 식품' not in d: return {'ok':False,'reason':'unexpected_description'}
 c['description']=line+d[d.index(' · 식품'):]
 p.write_text(json.dumps(c,ensure_ascii=False),encoding='utf-8')
 return {'ok':True,'description':c['description']}
