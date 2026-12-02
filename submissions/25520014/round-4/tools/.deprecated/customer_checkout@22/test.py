import time,json,base64
def _pl(j):
    p=j.split('.')[1];p+='='*(-len(p)%4)
    return json.loads(base64.urlsafe_b64decode(p.encode()).decode())
def test(run,kit):
    now=int(time.time())
    units=[{'sku':'G1','name':'사과','grade':'A','cost':1000,'expires_at':now+100*3600,'unit_id':'u1','cert':'c'},{'sku':'G2','name':'둥굴레차','grade':'B','cost':2000,'expires_at':now+100*3600,'unit_id':'u2','cert':'c'}]
    r=run({'text':'사과 주세요','_units':units,'_llm':{'matches':[1,2],'none':[]},'claimed_from':'t'},kit)
    assert r['reply'].rstrip().endswith('결제: buy에 가게 이름 inextro만 넣으세요(결제서를 옮겨 적지 마세요).'),r['reply']
    assert r['data'].get('options'),'options expected'
    r2=run({'text':'둥굴레차로 할게요','_units':units,'_llm':{'matches':[1],'none':[]},'_last':{'ts':now,'opts':[{'name':'둥굴레차','unit':'u2'}]},'claimed_from':'t'},kit)
    assert 'options' not in r2['data'],r2['data']
    assert _pl(r2['data']['checkout_jwt'])['item']=='G2'
    assert r2['reply'].rstrip().endswith('만 넣으세요(결제서를 옮겨 적지 마세요).')
    r3=run({'text':'바나나 있어요','_units':units,'_llm':{'matches':[],'none':['바나나']},'claimed_from':'t'},kit)
    assert r3['state']=='input_required' and '결제:' not in r3['reply']
    r4=run({'text':'사과','_units':units,'_llm':'timeout','claimed_from':'t'},kit)
    assert r4['data'].get('checkout_jwt')
    return True
