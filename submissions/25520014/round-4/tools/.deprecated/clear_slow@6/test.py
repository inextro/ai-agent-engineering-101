def test(run,kit):
    now=100000
    units=[{'sku':'GX','cost':11464,'expires_at':now+400*3600,'name':'x'}]
    st=[{'sku':'GX','ts':now-7200,'amount':18312}]
    for i in range(21):
        for j in range(2):
            st.append({'sku':'GO%d'%i,'ts':now-7200,'amount':1000})
    r=run({'units':units,'settles':st,'prices':{},'now':now},kit)
    assert r['changes']==[],r
    st2=[{'sku':'GX','ts':now-7200,'amount':10000}]+st[1:]
    r=run({'units':units,'settles':st2,'prices':{},'now':now},kit)
    assert len(r['changes'])==1 and r['changes'][0]['old']==14330 and r['changes'][0]['price']==11789,r
    r=run({'units':units,'settles':st,'prices':{'GX':14330},'now':now},kit)
    assert r['changes']==[],r
