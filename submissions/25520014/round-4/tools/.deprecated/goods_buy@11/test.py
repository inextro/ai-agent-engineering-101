def test(run, kit):
    P={'skus':{'fridge':{'buy':1,'profit':50000,'price':532000},'tv':{'buy':0,'profit':90000,'price':300000}}}
    r=run({'test_plan':P,'test_bal':5000000,'test_units':[]},kit)
    assert r['ok'] and r['sku']=='fridge' and r['payment_attempted'], r
    r=run({'test_plan':P,'test_over':{'fridge':{'max':0}}},kit)
    assert not r['ok'] and r['refused'][0]['reason']=='override_max', r
    r=run({'test_plan':P,'sku':'tv'},kit)
    assert r['reason']=='buy_is_0', r
    r=run({'test_plan':P,'test_bal':3100000},kit)
    assert r['refused'][0]['reason']=='balance_floor', r
    r=run({'test_plan':P,'test_units':[{'kind':'goods','sku':'x','cost':1400000}]},kit)
    assert r['refused'][0]['reason']=='goods_cost_limit', r
    r=run({'test_plan':P,'test_units':[{'kind':'goods','sku':'x','cost':1}]*8},kit)
    assert r['reason']=='max_units', r
