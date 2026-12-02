def test(run, kit):
    K={'A':'food','B':'food','C':'food','N':'appliance'}
    a=run({'items':[{'sku':'A','q':6,'cost':5000},{'sku':'B','q':4,'cost':5000},{'sku':'C','q':4,'cost':4000}],'test_kinds':K,'test_window':50000},kit)
    assert a['buys']==['A','B'], a
    b=run({'items':[{'sku':'A','q':2,'cost':1000}],'test_kinds':K,'test_balance':4000000},kit)
    assert b['buys']==[] and b['cut']=='balance_below_floor', b
    c=run({'items':[{'sku':'N','q':2,'cost':1000}],'test_kinds':K},kit)
    assert c['buys']==[] and c['rejected'][0]['reason']=='not_food', c
    d=run({'items':[{'sku':'A','q':9,'cost':1000}],'test_kinds':K,'dry_run':True},kit)
    assert d['paid']==0 and d['status']=='dry_run', d
    return True
