def test(run, kit):
    K={'A':'food','B':'food'}
    base={'test_kinds':K}
    its=[{'sku':'A','q':2,'cost':12500,'rank':15},{'sku':'B','q':1,'cost':35000,'rank':16}]
    r=run(dict(base,items=its,test_cost=200000,test_rev=80000),kit)
    assert r['net']==120000 and r['room']==30000, r
    assert r['buys']==[('A',2)] and r['cut']=='daily_limit', r
    r=run(dict(base,items=its,test_balance=4399999),kit)
    assert r['buys']==[] and r['cut']=='balance_below_floor', r
    r=run(dict(base,items=[{'sku':'A','q':1,'cost':1000,'rank':15}],test_balance=4401000),kit)
    assert r['buys']==[('A',1)], r
    r=run(dict(base,items=[{'sku':'A','q':1,'cost':15000,'rank':15}],test_stock=390000),kit)
    assert r['buys']==[] and r['cut']=='stock_limit', r
    r=run(dict(base,items=[{'sku':'A','q':1,'cost':15000,'rank':15}],test_stock=380000),kit)
    assert r['buys']==[('A',1)], r
    r=run(dict(base,items=[{'sku':'A','q':1,'cost':1000,'rank':3,'stock':1,'settles_6h':10}]),kit)
    assert r['buys']==[('A',2)], r
    r=run(dict(base,items=[{'sku':'A','q':1,'cost':1000,'rank':3,'stock':0,'settles_6h':60}]),kit)
    assert r['buys']==[('A',5)], r
    r=run(dict(base,items=[{'sku':'X','q':1,'cost':1000}]),kit)
    assert r['rejected'] and r['buys']==[], r
    r=run(dict(base,items=[{'sku':'A','q':6,'cost':20000,'rank':15}]),kit)
    assert r['buys']==[] and r['cut']=='window_limit', r
