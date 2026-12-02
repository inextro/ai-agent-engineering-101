def test(run, kit):
    items=[{'sku':'G1','q':1,'cost':1000,'rank':None}]
    k={'G1':'food'}
    a=run({'items':items,'test_kinds':k,'test_balance':4100000},kit)
    assert a['buys']==[('G1',1)], a
    b=run({'items':items,'test_kinds':k,'test_balance':3990000},kit)
    assert b['buys']==[] and b['cut']=='balance_below_floor', b
    c=run({'items':items,'test_kinds':k,'test_balance':4000500},kit)
    assert c['buys']==[], c
    d=run({'items':[{'sku':'G1','q':1,'cost':1000,'rank':None,'shelf_hours':36}],'test_kinds':k,'test_balance':9000000},kit)
    assert d['buys']==[], d
