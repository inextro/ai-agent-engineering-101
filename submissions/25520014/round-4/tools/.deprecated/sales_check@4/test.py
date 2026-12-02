def test(run, kit):
    ev=[{'seq':8842,'kind':'expire','data':{'shop':kit.name,'sku':'Gsal','name':'salad','units':1,'cost':2435}},
        {'seq':8843,'kind':'expire','data':{'shop':'other-shop','sku':'Gsal','name':'salad','units':1,'cost':999}}]
    r=run({'events':ev},kit)
    assert len(r['expired'])==1 and r['expired'][0]['seq']==8842 and r['expired'][0]['cost']==2435
    assert r['expired_cost_total']==2435
