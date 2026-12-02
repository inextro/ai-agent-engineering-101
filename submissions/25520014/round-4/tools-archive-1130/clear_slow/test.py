def test(run,kit):
    g=run.__globals__
    col=g['collect']
    recs=[{'seq':1,'ts':100,'kind':'settle','data':{'sku':'GA','amount':1000,'shop':'o'}},
    {'seq':2,'ts':200,'kind':'settle','data':{'order':'x','shop':'inextro','sealed':'s'}},
    {'seq':3,'ts':300,'kind':'settle','data':{'order':'y','shop':'other','sealed':'s'}}]
    calls=[]
    def op(seq,ts):
        calls.append(seq);return {'sku':'GB','amount':500}
    st=[]
    sk=col(recs,'inextro',op,st)
    assert calls==[2],calls
    assert len(st)==2 and st[1]['sku']=='GB' and st[1]['amount']==500
    assert sk==0
    st2=[]
    col(recs,'inextro',None,st2)
    assert len(st2)==1
    r=run({'units':[],'settles':[],'now':1000},kit)
    assert r['changes']==[]
    return True
