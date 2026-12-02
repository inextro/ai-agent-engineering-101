def test(run,kit):
    ap=run.__globals__['append_page']
    s={'last_seq':0,'entries':[]}
    page=[{'seq':1,'kind':'settle','ts':1,'data':{'sku':'GA','amount':5}},{'seq':2,'kind':'settle','ts':2,'data':{'order':'o','shop':'inextro','sealed':'x'}},{'seq':3,'kind':'settle','ts':3,'data':{'order':'p','shop':'other','sealed':'y'}},{'seq':4,'kind':'order','ts':4,'data':{}}]
    calls=[]
    def op(q,t):
        calls.append(q);return {'sku':'GB','amount':9}
    done=ap(s,page,'inextro',op)
    assert done is True and calls==[2]
    assert len(s['entries'])==3 and s['entries'][1]['data']['sku']=='GB'
    assert s['entries'][2]['data'].get('sealed') and s['last_seq']==4
    return True
