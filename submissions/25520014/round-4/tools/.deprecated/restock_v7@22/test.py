def test(run,kit):
 cat=[{'sku':'a','kind':'food','shelf_hours':96},{'sku':'b','kind':'food','shelf_hours':48},{'sku':'c','kind':'goods','shelf_hours':720}]
 log=[{'sku':'a','qty':4,'tx_hash':'x','window_closes':123},{'sku':'a','qty':6,'tx_hash':'x','window_closes':99}]
 r=run({'items':[{'sku':'a','qty':6},{'sku':'b','qty':1},{'sku':'c','qty':1},{'sku':'z','qty':1}],'test_catalog':cat,'test_log':log},kit)
 assert r['checks']==[{'qty':2,'reason':None},{'qty':0,'reason':'short_shelf'},{'qty':0,'reason':'not_food_or_unknown'},{'qty':0,'reason':'not_food_or_unknown'}]
 assert run({'items':[{'sku':'a','qty':1}],'test_catalog':cat,'test_log':[{'sku':'a','qty':6,'tx_hash':'x','window_closes':123}]},kit)['checks'][0]['reason']=='sku_window_limit'
 a=run({'items':[{'qty':2,'price':3188}],'test_quote':{'total':167000,'storage':163000}},kit);assert a['unit']==2000 and a['margin_ok']
 b=run({'items':[{'qty':2,'price':3188}],'test_quote':{'total':4000}},kit);assert b['unit']==2000 and b['margin_ok']
