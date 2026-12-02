import re
def test(run,kit):
 r=run({'units':[{'kind':'goods','sku':'G84e88e11','name':'삼성 건조기','price':500000},{'kind':'food','sku':'f','product_name':'사과','grade':'A','price':1000,'expires_at':2000000000}],'prices':{'G84e88e11':{'price':490000},'f':{'price':900}},'now':1700000000},kit)
 assert r['text'].startswith('inextro: 가전 시장가보다 싸게')
 assert '삼성 건조기' in r['text'] and '보증 72h' in r['text'] and '490,000원' in r['text']
 assert not re.search(r'G[0-9a-fA-F]{8}',r['text']) and len(r['text'])<240
