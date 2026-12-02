import time
def _u(uid,sku,name,grade,kind,cost,exp=None):
    n=int(time.time())
    d={'unit_id':uid,'sku':sku,'product_name':name,'grade':grade,'kind':kind,'cost':cost,'cert':'x','supplied_at':n}
    if exp:d['expires_at']=n+exp
    return d
def test(run,kit):
    kim=[_u('u1','K1','[호랑이김치] 포기김치 배추김치 2kg','C','food',3000,86400*3)]
    r=run({'text':'배추김치 찾습니다','claimed_from':'t','_units':kim,'_llm':{'matches':[1],'none':[],'note':''}},kit)
    assert not r['reply'].startswith('none'),r
    assert r['data'].get('checkout_jwt'),r
    r=run({'text':'C등급은 싫어요, 배추김치','claimed_from':'t','_units':kim,'_llm':{'matches':[1],'none':[]}},kit)
    assert r['reply'].startswith('none'),r
    mat=[_u('g1','G1','퀸 매트리스 라텍스','B','goods',200000)]
    r=run({'text':'매트리스 사이즈 알려주세요','claimed_from':'t','_units':mat,'_llm':{'matches':[1],'none':[],'note':'퀸 사이즈입니다. 구매하면 시장이 바로 전달합니다.'}},kit)
    first=r['reply'].split(chr(10))[0]
    assert '유통기한' not in first,r
    assert '퀸 사이즈입니다' in r['reply'],r
    return True
