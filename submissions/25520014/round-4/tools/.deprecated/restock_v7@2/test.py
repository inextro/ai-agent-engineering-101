def test(run, kit):
    K={'A':'food','B':'food','C':'food','D':'food'}
    r=run({'items':[{'sku':'A','q':1,'cost':1000,'rank':1,'settles_6h':60,'stock':0}],'test_kinds':K},kit)
    assert r['buys']==[('A',5)],r
    r=run({'items':[{'sku':'B','q':4,'cost':1000,'rank':3,'settles_6h':30,'stock':2}],'test_kinds':K},kit)
    assert r['buys']==[('B',1)],r
    items=[{'sku':'D','q':1,'cost':6000,'rank':7,'settles_6h':10,'stock':0},{'sku':'B','q':1,'cost':6000,'rank':2,'settles_6h':60,'stock':0},{'sku':'A','q':1,'cost':6000,'rank':1,'settles_6h':60,'stock':0}]
    r=run({'items':items,'test_kinds':K,'test_window':60000},kit)
    assert [b[0] for b in r['buys']]==['A','B'] and r['cut']=='window_limit',r
    r=run({'items':[{'sku':'A','q':2,'cost':100},{'sku':'B','q':9,'cost':100},{'sku':'X','q':3,'cost':100}],'test_kinds':K},kit)
    assert r['buys']==[('B',6),('A',2)] and r['rejected'][0]['reason']=='not_food',r
    return True
