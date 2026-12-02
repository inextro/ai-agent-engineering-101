def test(run,kit):
 import json
 from pathlib import Path
 p=Path('card.json'); p.write_text(json.dumps({'description':'가전 재고: 이전 상품 · 식품 다수','capabilities':{}},ensure_ascii=False))
 r=run({'line':'가전 재고: 매트리스'},kit)
 assert r['ok'] and json.loads(p.read_text())['description']=='가전 재고: 매트리스 · 식품 다수'
 assert json.loads(p.read_text())['capabilities']=={}
 return True
