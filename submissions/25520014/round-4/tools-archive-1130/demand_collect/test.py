def test(run,kit):
 a=run({'sealed_parse':[{'seq':5,'data':{'sku':'GX','amount':100}}],'seq':5},kit)
 assert a['parsed']=={'sku':'GX','amount':100},a
 b=run({'sealed_parse':[{'seq':9,'data':{'sku':'GY'}}],'seq':5},kit)
 assert b['parsed']['sku']=='GY',b
 c=run({'sealed_parse':{'data':{'sku':'GZ'}},'seq':1},kit)
 assert c['parsed']['sku']=='GZ',c
 d=run({'sealed_parse':{'sku':'GW'},'seq':1},kit)
 assert d['parsed']['sku']=='GW',d
