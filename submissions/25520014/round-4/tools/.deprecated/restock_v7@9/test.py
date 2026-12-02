def test(run, kit):
    K={'A':'food','B':'food','C':'food','D':'food'}
    r=run({'items':[{'sku':'A','q':3,'cost':1000,'rank':15,'shelf_hours':36},{'sku':'B','q':3,'cost':1000,'rank':3,'settles_6h':10,'stock':0,'shelf_hours':36}],'test_kinds':K},kit)
    assert all(s!='A' for s,_ in r['buys']), r
    assert ('B',1) in r['buys'], r
    r=run({'items':[{'sku':'A','q':2,'cost':1000,'rank':12,'shelf_hours':96},{'sku':'B','q':0,'cost':1000,'rank':1,'settles_6h':10,'stock':0,'shelf_hours':96}],'test_kinds':K,'test_sales':{'A':{'n':4,'profit':500}}},kit)
    assert r['buys'][0][0]=='A', r
    r=run({'items':[{'sku':'D','q':2,'cost':1000,'rank':12,'shelf_hours':96}],'test_kinds':K,'test_onhand':{'D':3},'test_sales':{}},kit)
    assert r['buys']==[] and r['rejected'][0]['reason']=='slow_on_hand', r
    r=run({'items':[{'sku':'C','q':0,'cost':1000,'rank':2,'settles_6h':10,'stock':1,'shelf_hours':96}],'test_kinds':K},kit)
    assert r['buys']==[('C',2)], r
    r=run({'items':[{'sku':'X','q':1,'cost':10,'rank':12}],'test_kinds':{'X':'appliance'}},kit)
    assert r['rejected'][0]['reason']=='not_food', r
