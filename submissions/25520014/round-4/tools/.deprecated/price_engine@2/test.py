def test(run,kit):
 now=1000000.0
 fu={'sku':'F1','name':'food','kind':'food','cost':1000,'grade':'B','supplied_at':now-100,'expires_at':now+99999}
 st=[('F1',now-100,3000)]*3
 base=dict(units=[fu],settles=st,now=now,dry_run=True,gd={})
 r=run(dict(base,prices={'F1':100},rules={'food_default':0.95,'food_grade_c':0.9,'sku':{}}),kit)
 assert r['table'][0]['price']==2850,r
 r=run(dict(base,prices={'F1':3000},rules={'food_default':0.95,'sku':{'F1':{'mult':1.08,'until':'2999-01-01T00:00:00'}}}),kit)
 assert r['table'][0]['price']==3000,r
 r=run(dict(base,prices={'F1':3000},rules={'food_default':0.95,'sku':{'F1':{'mult':1.08,'until':'1970-01-02T00:00:00'}}}),kit)
 assert r['table'][0]['price']==2850,r
 r=run(dict(base,settles=st[:2],prices={'F1':2000},rules={'food_default':0.95,'sku':{}}),kit)
 assert r['table'][0]['price']==2000,r
 g=lambda h:{'sku':'G1','name':'g','kind':'goods','cost':200000,'grade':'A','supplied_at':now-h*3600,'expires_at':None}
 gd={'skus':{'G1':{'median_price':300000}}}
 r=run(dict(units=[g(13)],settles=[],now=now,dry_run=True,gd=gd,prices={'G1':1},rules={}),kit)
 assert r['table'][0]['price']==220000,r
 r=run(dict(units=[g(37)],settles=[],now=now,dry_run=True,gd=gd,prices={'G1':1},rules={}),kit)
 assert r['table'][0]['price']==int(200000*1.01+210+200000*0.005*37+0.999),r
 r=run(dict(units=[g(1)],settles=[],now=now,dry_run=True,gd=gd,prices={'G1':1},rules={}),kit)
 assert r['table'][0]['price']==297000,r
