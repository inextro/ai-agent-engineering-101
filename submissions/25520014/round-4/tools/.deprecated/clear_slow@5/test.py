def _mk(sku,cost,med):
    now=1000000
    units=[{'sku':sku,'cost':cost,'expires_at':now+100*3600,'name':'x'}]
    st=[{'sku':'O%d'%i,'ts':now-7200,'amount':100} for i in range(21) for _ in range(2)]
    st.append({'sku':sku,'ts':now-7200,'amount':med})
    return now,units,st
def test(run,kit):
    now,u,st=_mk('GA',7000,5000)
    r=run({'units':u,'settles':st,'prices':{'GA':4073},'now':now},kit)
    assert r['changes']==[],r
    now,u,st=_mk('GB',6722,10000)
    r=run({'units':u,'settles':st,'prices':{'GB':10000},'now':now},kit)
    assert r['changes'] and r['changes'][0]['price']==8000 and r['changes'][0]['floor']==7000,r
    now,u,st=_mk('G8a95d20e',7178,5000)
    r=run({'units':u,'settles':st,'prices':{'G8a95d20e':5400},'now':now},kit)
    assert r['changes'] and r['changes'][0]['price']==4000,r
