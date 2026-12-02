def test(run,kit):
 r=run({'units':[{'kind':'goods','sku':'g','product_name':'냉장고','price':500000},{'kind':'food','sku':'f','product_name':'사과','grade':'A','price':1000,'expires_at':2000000000}],'prices':{'g':{'price':490000},'f':{'price':900}},'now':1700000000},kit)
 assert r['text'].startswith('inextro: 가전 시장가보다 싸게')
 assert '보증 72h' in r['text'] and '490,000원' in r['text']
 assert len(r['text'])<240
