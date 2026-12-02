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
 def gu(sku,cost,hrs):
  return {'sku':sku,'name':'g','kind':'goods','cost':cost,'supplied_at':now-hrs*3600}
 rl={'food_default':0.95,'sku':{}}
 gd={'skus':{'FR':{'median_price':552559,'median_price_6h':532181,'sales_6h':8,'last_price':539000},'TV':{'median_price':300000,'median_price_6h':None,'sales_6h':0,'last_price':290000},'X':{'median_price':347851,'median_price_6h':None,'sales_6h':1,'last_price':300000}}}
 r=run(dict(units=[gu('FR',427098,1)],settles=[],now=now,dry_run=True,gd=gd,prices={'FR':552559},rules=rl),kit)
 assert r['table'][0]['price']==526860,r
 r=run(dict(units=[gu('TV',211603,2.5)],settles=[],now=now,dry_run=True,gd=gd,prices={'TV':300000},rules=rl),kit)
 assert r['table'][0]['price']==232763,r
 r=run(dict(units=[gu('X',200000,1)],settles=[],now=now,dry_run=True,gd=gd,prices={'X':1},rules=rl),kit)
 assert r['table'][0]['price']==297000,r
 r2=run(dict(units=[gu('X',200000,1)],settles=[],now=now,dry_run=True,gd=gd,prices={'X':297000},rules=rl),kit)
 assert r2['changed']==0,r2
 r=run(dict(units=[gu('X',290000,1)],settles=[],now=now,dry_run=True,gd=gd,prices={'X':1},rules=rl),kit)
 assert r['table'][0]['price']>=int(290000*1.01+210),r
