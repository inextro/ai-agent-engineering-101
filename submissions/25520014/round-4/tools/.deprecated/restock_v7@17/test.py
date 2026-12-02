def test(run,kit):
 r=run({'items':[{'sku':'Gab7c8b3d','q':1,'cost':3815,'rank':1,'price':7770,'shelf_hours':96}],'test_kinds':{'Gab7c8b3d':'food'},'test_shelf':{'Gab7c8b3d':96}},kit)
 assert r['buys']==[('Gab7c8b3d',1)], r
 r=run({'items':[{'sku':'X','q':6,'cost':100,'rank':20,'price':1000,'shelf_hours':24}],'test_kinds':{'X':'food'},'test_shelf':{'X':24}},kit)
 assert r['buys']==[] and r['rejected'][0]['reason']=='short_shelf', r
 r=run({'items':[{'sku':'Y','q':6,'cost':300,'rank':5,'price':1000,'shelf_hours':96}],'test_kinds':{'Y':'food'},'test_shelf':{}},kit)
 assert r['buys']==[('Y',6)], r
 r=run({'items':[{'sku':'Z','q':6,'cost':300,'rank':5,'price':1000,'shelf_hours':96}],'test_kinds':{'Z':'food'},'test_shelf':{},'test_stock':249000},kit)
 assert r['buys']==[] and r['cut']=='stock_limit', r
 return True
