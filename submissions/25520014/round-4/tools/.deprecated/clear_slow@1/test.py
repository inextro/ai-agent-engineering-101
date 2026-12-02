def test(run,kit):
    now=1000000;e=now+10*3600
    st=[]
    for i in range(20):
        st+=[{'sku':'T%d'%i,'ts':now-100,'amount':10000}]*5
    st+=[{'sku':'S3','ts':now-100,'amount':10000}]*3
    st+=[{'sku':'S1','ts':now-100,'amount':10000},{'sku':'LOW','ts':now-100,'amount':10000},{'sku':'SH','ts':now-100,'amount':10000}]
    U=lambda s,c,l=e:{'sku':s,'cost':c,'expires_at':l,'kind':'food'}
    units=[U('T0',1000),U('S3',1000),U('S1',1000),U('LOW',9000),U('NM',5000),U('SH',9000,now+3600)]
    r=run({'units':units,'settles':st,'now':now,'prices':{}},kit)['changes']
    m={c['sku']:c['price'] for c in r}
    assert 'T0' not in m,m
    assert 'S3' not in m,m
    assert m['S1']==8000,m
    assert m['LOW']==int(9000*1.01+0.999)+210,m
    assert m['NM']==int(5000*1.01+0.999)+210,m
    assert m['SH']==8000,m
