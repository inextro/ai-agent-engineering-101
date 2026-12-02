def test(run,kit):
 items=[{'sku':'G1','q':1,'cost':1000,'rank':3,'settles_6h':10}]
 r=run({'items':items,'test_kinds':{'G1':'food'},'test_balance':3500000},kit)
 assert r['status']=='dry_run' and len(r['buys'])==1, r
 r2=run({'items':items,'test_kinds':{'G1':'food'},'test_balance':2999999},kit)
 assert r2['buys']==[] and r2['cut']=='balance_below_floor', r2
 r3=run({'items':items,'test_kinds':{'G1':'food'},'test_balance':3000500},kit)
 assert r3['buys']==[] and r3['cut']=='balance_after_below_floor', r3
