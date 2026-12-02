def test(run,kit):
    now=1000000
    units=[{'sku':'A','cost':1000,'expires_at':now+10**6,'name':'a'}]
    st=[{'sku':'A','ts':now-100*i,'amount':3000} for i in range(30)]
    r=run({'units':units,'settles':st,'prices':{'A':3000},'now':now},kit)
    assert r['changes']==[],r
    assert r['maxpages']>=100
    st2=[{'sku':'B','ts':now-100*i,'amount':3000} for i in range(30)]
    r=run({'units':units,'settles':st2,'prices':{'A':3000},'now':now},kit)
    assert r['changes'] and r['changes'][0]['price']>=1020,r
