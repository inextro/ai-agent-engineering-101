def test(run,kit):
 items=[{'sku':'G1','q':1,'cost':1000,'rank':3,'settles_6h':10}]
 r=run({'items':items,'test_kinds':{'G1':'food'},'test_balance':3500000},kit)
 assert r['status']=='dry_run' and len(r['buys'])==1, r
 r2=run({'items':items,'test_kinds':{'G1':'food'},'test_balance':2999999},kit)
 assert r2['buys']==[] and r2['cut']=='balance_below_floor', r2
 r3=run({'items':items,'test_kinds':{'G1':'food'},'test_balance':3000500},kit)
 assert r3['buys']==[] and r3['cut']=='balance_after_below_floor', r3
 r4=run({'test_food_cost':{'units':[{'sku':'A','cost':100},{'sku':'B','cost':500000},{'sku':'C','cost':50}],'kinds':{'A':'food','B':'goods','C':'food'}}},kit)
 assert r4['food_cost']==150, r4
