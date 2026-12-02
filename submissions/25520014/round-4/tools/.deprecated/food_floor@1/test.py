def test(run,kit):
    K={'F1':'food','F2':'food'}
    def mk(n,sku='F1',amt=2000): return [{'sku':sku,'amount':amt,'fee':20,'cost':1000} for _ in range(n)]
    def u(sku,g,n): return [{'sku':sku,'grade':g,'cost':1000} for _ in range(n)]
    r=run({'test_sales':mk(3),'test_units':u('F1','C',1),'test_kinds':K},kit)
    assert len(r['restock_items'])==1 and r['restock_items'][0]['q']==3
    r=run({'test_sales':mk(1),'test_units':u('F1','C',1),'test_kinds':K},kit)
    assert r['restock_items']==[]
    r=run({'test_sales':mk(2),'test_units':u('F1','B',2)+u('F1','C',5),'test_kinds':K},kit)
    assert r['restock_items'][0]['q']==1
    assert r['table'][0]['want']==1 and r['table'][0]['on_hand']==2
    r=run({'test_sales':mk(2,amt=900),'test_units':u('F1','C',1),'test_kinds':K},kit)
    assert r['table']==[]
