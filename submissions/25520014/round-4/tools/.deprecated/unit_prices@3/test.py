def test(run, kit):
    units=[{'sku':'A','unit':'u1','grade':'B','cost':1000,'expires_at':None},{'sku':'A','unit':'u2','grade':'B','cost':1000,'expires_at':200000}]
    r=run({'sku':'A','units':units,'prices':{'A':2000},'now':100000.0},kit)
    assert r['units'][0]['left_h'] is None
    assert r['units'][0]['price']==2000
    assert r['units'][1]['left_h']>0
