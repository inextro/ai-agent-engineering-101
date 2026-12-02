import time
def U(i,sku,name,g,cost=1000,h=50):
    return {'unit_id':'u'+str(i),'sku':sku,'name':name,'grade':g,'cost':cost,'expires_at':int(time.time())+h*3600}
def test(run,kit):
    units=[U(1,'G1','사과','B'),U(2,'G2','두부','A'),U(3,'G3','삼겹살','B')]
    r=run({'text':'두부와 사과 주세요','_units':units,'_llm':{'matches':[1,2],'none':[]}},kit)
    assert r['state']=='completed' and '사과' in r['reply'] and '두부' in r['reply'] and '삼겹살' not in r['reply'],r
    assert len(r['data']['options'])==1
    r=run({'text':'사과 주세요','_units':units,'_llm':'timeout'},kit)
    assert r['state']=='completed' and '사과' in r['reply'],r
    r=run({'text':'두부','_units':units,'_llm':{'matches':[2,99],'none':[]}},kit)
    assert r['state']=='completed' and '두부' in r['reply'] and 'options' not in r['data'],r
    assert 'shop_wallet' in r['data']
    r=run({'text':'두유','_units':units,'_llm':{'matches':[],'none':['두유']}},kit)
    assert r['reply'].startswith('none'),r
