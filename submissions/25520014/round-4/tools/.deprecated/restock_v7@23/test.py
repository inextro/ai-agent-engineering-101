def test(run,kit):
 cat=[{'sku':'a','kind':'food','shelf_hours':96},{'sku':'b','kind':'food','shelf_hours':48},{'sku':'c','kind':'goods','shelf_hours':720}]
 log=[{'sku':'a','qty':4,'tx_hash':'x','window_closes':123},{'sku':'a','qty':6,'tx_hash':'x','window_closes':99}]
 r=run({'items':[{'sku':'a','qty':6},{'sku':'b','qty':1},{'sku':'c','qty':1},{'sku':'z','qty':1}],'test_catalog':cat,'test_log':log},kit)
 assert r['checks']==[{'qty':2,'reason':None},{'qty':0,'reason':'short_shelf'},{'qty':0,'reason':'not_food_or_unknown'},{'qty':0,'reason':'not_food_or_unknown'}]
 assert run({'items':[{'sku':'a','qty':1}],'test_catalog':cat,'test_log':[{'sku':'a','qty':6,'tx_hash':'x','window_closes':123}]},kit)['checks'][0]['reason']=='sku_window_limit'
 a=run({'items':[{'qty':2,'price':3188}],'test_quote':{'total':167000,'storage':163000}},kit);assert a['unit']==2000 and a['margin_ok']
 b=run({'items':[{'qty':2,'price':3188}],'test_quote':{'total':4000}},kit);assert b['unit']==2000 and b['margin_ok']
 x=run({'items':[{'sku':'a','qty':1}],'test_rl':{'responses':[[429,{'wait':2}],[402,{'total':1}]],'closes_in':100}},kit)
 assert x['http']==402 and x['retries']==1 and x['calls']==2 and x['reason'] is None,x
 y=run({'items':[{'sku':'a','qty':1}],'test_rl':{'responses':[[429,{'wait':1}]],'closes_in':100}},kit)
 assert y['reason']=='rate_limited' and y['retries']==3 and y['calls']==4,y
 z=run({'items':[{'sku':'a','qty':1}],'test_rl':{'responses':[[429,{'wait':1}],[402,{}]],'closes_in':5}},kit)
 assert z['reason']=='rate_limited' and z['retries']==0 and z['calls']==1,z
