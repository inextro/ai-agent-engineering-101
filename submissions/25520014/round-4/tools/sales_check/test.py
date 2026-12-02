def test(run,kit):
 a=run({'sealed_parse':[{'seq':5,'data':{'sku':'GX','amount':100}}],'seq':5},kit)
 assert a['parsed']=={'sku':'GX','amount':100},a
 b=run({'sealed_parse':[{'seq':9,'data':{'sku':'GY','amount':7}}],'seq':5},kit)
 assert b['parsed']['sku']=='GY',b
 c=run({'sealed_parse':{'data':{'sku':'GZ','amount':3}},'seq':1},kit)
 assert c['parsed']['sku']=='GZ',c
 d=run({'sealed_parse':{'sku':'GW','amount':3},'seq':1},kit)
 assert d['parsed']['sku']=='GW',d
 e=run({'settle_events':[{'kind':'settle','seq':5,'ts':1,'data':{'sealed':1,'shop':kit.name}}],'sealed_stub':{5:{'sku':'GX','amount':100}}},kit)
 assert e['ours']==1 and e['revenue']==100,e
