def _led(now, sku, n, price=10000, cost=5000):
    out=[{'seq':sku+'s','ts':now-100,'kind':'supply','data':{'sku':sku,'qty':1,'total':cost}}]
    for i in range(n):
        out.append({'seq':'%s%d'%(sku,i),'ts':now-100,'kind':'settle','data':{'sku':sku,'amount':price,'shop':'other'}})
    return out
def test(run, kit):
    now=1000000.0
    cat=[{'sku':'A','kind':'food','shelf_hours':100},{'sku':'B','kind':'food','shelf_hours':100},{'sku':'C','kind':'food','shelf_hours':100}]
    led=_led(now,'A',324)
    r=run({'test_ledger':led,'test_catalog':cat,'test_stock':{},'now':now},kit)
    a=[x for x in r['items'] if x['sku']=='A'][0]
    assert a['q']==3, a
    r=run({'test_ledger':led,'test_catalog':cat,'test_stock':{'A':1},'now':now},kit)
    a=[x for x in r['items'] if x['sku']=='A'][0]
    assert a['q']==2, a
    r=run({'test_ledger':led,'test_catalog':cat,'test_stock':{'A':3},'now':now},kit)
    a=[x for x in r['items'] if x['sku']=='A'][0]
    assert a['q']==0, a
    assert not [x for x in r['restock_items'] if x['sku']=='A']
    led2=_led(now,'A',324)+_led(now,'B',27)
    r=run({'test_ledger':led2,'test_catalog':cat,'test_stock':{'A':1},'now':now},kit)
    assert r['items'][0]['sku']=='B' and r['items'][0]['q']==1, r['items']
    return 'ok'
