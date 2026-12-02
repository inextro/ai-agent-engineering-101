def test(run,kit):
    now=1800000000
    cat=[{'sku':'A','kind':'food','shelf_hours':120},{'sku':'B','kind':'food','shelf_hours':24},{'sku':'C','kind':'food','shelf_hours':120}]
    led=[]
    for i in range(40):
        for s,p in (('A',3200),('B',3200),('C',2100)):
            led.append({'seq':i*3+1,'ts':now-i*3000,'kind':'settle','data':{'sku':s,'amount':p,'shop':'x'}})
    for s,c in (('A',2000),('B',2000),('C',1800)):
        led.append({'seq':9999,'ts':now-100,'kind':'supply','data':{'sku':s,'qty':2,'total':2*c,'shop':'y'}})
    r=run({'test_ledger':led,'test_catalog':cat,'now':now},kit)['items']
    ids=[x['sku'] for x in r]
    assert 'A' in ids and [x for x in r if x['sku']=='A'][0]['q']>=1,r
    assert 'B' not in ids,r
    assert 'C' not in ids,r
