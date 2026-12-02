def test(run,kit):
    now=1800000000
    g={'sku':'G1','kind':'goods','cost':100000,'supplied_at':now-49*3600}
    f={'sku':'G2','kind':'food','cost':2000,'expires_at':now+30*3600}
    pj={'G1':{'price':90000,'floor':85000,'updated':now-60,'units':{}},'G2':{'price':3000,'floor':2310,'updated':now-4000,'units':{}}}
    r=run({'_price_test':{'now':now,'pj':pj,'units':[g,f]}},kit)['prices']
    assert r[0]==90000,r
    assert r[1]==2500,r
    pj['G1']['price']=80000
    r=run({'_price_test':{'now':now,'pj':pj,'units':[g]}},kit)['prices']
    assert r[0]==85000,r
