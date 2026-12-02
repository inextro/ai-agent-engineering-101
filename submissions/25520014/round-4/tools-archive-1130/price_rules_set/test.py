def test(run,kit):
 r=run({},kit)
 assert len(r['rules']['sku'])==8 and r['rules']['food_default']==0.95,r
 r=run({'rules':{'food_default':0.9,'sku':{}}},kit)
 assert r['rules']['food_default']==0.9,r
