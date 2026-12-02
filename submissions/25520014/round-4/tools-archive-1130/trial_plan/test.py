def test(run,kit):
    g=run.__globals__
    sd=g['settle_data']
    calls=[]
    def op(seq,ts):
        calls.append(seq);return {'sku':'GX','amount':5}
    assert sd({'seq':1,'data':{'sku':'GA','amount':1}},'inextro',op)['sku']=='GA'
    assert sd({'seq':2,'data':{'order':'o','shop':'inextro','sealed':'s'}},'inextro',op)['sku']=='GX'
    assert sd({'seq':3,'data':{'order':'o','shop':'other','sealed':'s'}},'inextro',op) is None
    assert calls==[2]
    cat=[{'sku':'GM','kind':'food','name':'서울우유','shelf_hours':96,'wholesale':2000}]
    r=run({'test_cat':cat,'test_asks':['우유 있어요','우유요','우유'],'test_sold':{'GM':3}},kit)
    assert len(r['items'])==1 and r['items'][0]['sku']=='GM'
    return True
