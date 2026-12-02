def test(run,kit):
    kinds={'A1':'food','T1':'food','T2':'food','T3':'food','G1':'goods','G2':'goods'}
    shelf={'A1':96,'T1':96,'T2':96,'T3':96,'G1':200,'G2':200}
    items=[{'sku':'A1','q':2,'cost':5000,'rank':15},
           {'sku':'T1','q':1,'cost':16980,'trial':True},
           {'sku':'T2','q':2,'cost':15000,'trial':True},
           {'sku':'T3','q':1,'cost':3000,'trial':True},
           {'sku':'G1','q':3,'cost':26000,'trial_goods':True}]
    r=run({'items':items,'test_kinds':kinds,'test_shelf':shelf},kit)
    b=dict(r['buys'])
    assert b.get('A1')==2, r
    assert b.get('T1')==1, r
    assert 'T2' not in b, r
    assert b.get('T3')==1, r
    assert b.get('G1')==1, r
    r2=run({'items':[{'sku':'G2','q':1,'cost':26000,'trial_goods':True}],'test_kinds':{'G2':'goods'},'test_onhand':{'G2':1}},kit)
    assert r2['buys']==[], r2
    r3=run({'items':[{'sku':'G1','q':1,'cost':26000}],'test_kinds':kinds},kit)
    assert r3['buys']==[] and r3['rejected'][0]['reason']=='not_food', r3
    r4=run({'items':[{'sku':'S1','q':3,'cost':5000,'rank':15}],'test_kinds':{'S1':'food'},'test_shelf':{'S1':36}},kit)
    assert r4['buys']==[], r4
