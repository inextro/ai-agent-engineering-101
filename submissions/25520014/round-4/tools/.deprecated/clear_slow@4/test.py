def test(run,kit):
    now=1000000
    def u(sku,cost=1000):
        return {'sku':sku,'name':'n'+sku,'cost':cost,'expires_at':now+10*3600,'kind':'food'}
    units=[u('A'),u('B'),u('C'),u('D')]
    settles=[{'sku':'D','ts':now-100*i,'amount':5000} for i in range(5)]
    r=run({'units':units,'settles':settles,'now':now,'prices':{'A':9000,'B':9000,'C':9000,'D':9000}},kit)
    s=sorted(c['sku'] for c in r['changes'])
    assert s==['A','B','C'],s
    assert all('floor' in c and 'units' in c and 'exp_h' in c for c in r['changes'])
