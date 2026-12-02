def test(run, kit):
    kinds={'F':'food'}
    sales=[{'sku':'F','amount':3000,'fee':240,'cost':1000},{'sku':'F','amount':3000,'fee':240,'cost':1000}]
    units=[{'sku':'F','grade':'C','hours_left':20,'cost':1000},{'sku':'F','grade':'C','hours_left':20,'cost':1000}]
    r=run({'test_sales':sales,'test_units':units,'test_kinds':kinds},kit)
    row=r['table'][0]
    assert row['on_hand']==2 and row['want']==1, r
    assert r['restock_items'][0]['q']==1
    units2=[{'sku':'F','grade':'C','hours_left':5,'cost':1000}]
    r=run({'test_sales':sales,'test_units':units2,'test_kinds':kinds},kit)
    assert r['table'][0]['on_hand']==0 and r['table'][0]['want']==3
    sales_nc=[{'sku':'F','amount':3000,'fee':240,'cost':None},{'sku':'F','amount':3000,'fee':240,'cost':None}]
    r=run({'test_sales':sales_nc,'test_units':[],'test_kinds':kinds},kit)
    assert r['restock_items']==[] and r['table'][0]['result']=='skipped_no_cost', r
    r=run({'test_sales':sales_nc,'test_units':[],'test_kinds':kinds,'test_supply':{'F':[1000,1200,1100]}},kit)
    assert r['restock_items'][0]['cost']==1100, r
    r=run({'test_sales':sales[:1],'test_units':[],'test_kinds':kinds},kit)
    assert r['restock_items']==[]
    u3=[{'sku':'F','grade':'B','hours_left':30,'cost':1000}]*3
    r=run({'test_sales':sales,'test_units':u3,'test_kinds':kinds},kit)
    assert r['restock_items']==[] and r['table'][0]['result']=='enough'
