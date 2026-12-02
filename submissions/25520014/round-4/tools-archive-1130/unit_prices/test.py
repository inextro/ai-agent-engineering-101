def test(run,kit):
 now=1000000
 units=[{'sku':'A','unit':'1','grade':'C','cost':4609,'kind':'food','expires_at':now+17280},{'sku':'A','unit':'2','grade':'A','cost':10000,'kind':'food','expires_at':now+14399},{'sku':'A','unit':'3','grade':'A','cost':10000,'kind':'goods','supplied_at':now-3600,'expires_at':None}]
 r=run({'sku':'A','units':units,'prices':{'A':5050},'now':now},kit)
 assert [x['price'] for x in r['units']]==[5050,2020,10360]
 assert r['units'][2]['left_h'] is None
 units[0]['expires_at']=now+14400
 assert run({'sku':'A','units':units,'prices':{'A':1000},'now':now},kit)['units'][0]['price']==5050
