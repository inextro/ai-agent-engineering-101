def test(run,kit):
 now=2000000;cost=410208
 def price(hours, sales=None, gd=None):
  u={'sku':'G','kind':'goods','cost':cost,'supplied_at':now-hours*3600}
  a={'now':now,'units':[u],'settles':[],'sales':sales or [],'prices':{},'rules':{},'gd':gd or {'skus':{'G':{'median_price':538670,'sales_6h':0}}},'dry_run':True}
  return run(a,kit)['table'][0]['price']
 assert price(20)==527897
 assert price(49)==503285
 assert price(300)==348677
 assert price(49,[('G',now-20*3600)])==527897
 assert price(20,gd={'skus':{'G':{'median_price':538670,'median_price_6h':500000,'sales_6h':2}}})==490000
 a={'now':now,'units':[{'sku':'F','kind':'food','cost':1000,'expires_at':now+50000}],'settles':[],'sales':[],'prices':{'F':2000},'rules':{},'gd':{},'dry_run':True}
 assert run(a,kit)['table'][0]['price']==2000
