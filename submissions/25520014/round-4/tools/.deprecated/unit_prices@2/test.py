def test(run,kit):
 now=1000000
 units=[{'unit':'u1','sku':'GX','cost':4000,'grade':'B','expires_at':now+3*3600},{'unit':'u2','sku':'GY','cost':1000,'grade':'A','expires_at':now+100*3600}]
 o=run({'sku':'GX','units':units,'prices':{},'now':now},kit)
 assert o['base_src']=='cost125' and len(o['units'])==1 and o['units'][0]['price']>0,o
 o=run({'sku':'GY','units':units,'prices':{'GY':2000},'now':now},kit)
 assert o['units'][0]['price']==2000 and o['base']==2000,o
 o=run({'sku':'GZ','units':units,'prices':{},'now':now},kit)
 assert o['units']==[],o
