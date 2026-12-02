def test(run,kit):
 now=10000000
 for hrs,want in [(37,220390),(49,207310),(200,185300)]:
  u=[{'sku':'G','kind':'goods','cost':218000,'supplied_at':now-hrs*3600}]
  r=run({'units':u,'settles':[],'sales':[],'prices':{'G':300000},'rules':{},'gd':{},'now':now,'dry_run':True},kit)
  assert r['table'][0]['price']==want,r
 u=[{'sku':'G','kind':'goods','cost':218000,'supplied_at':now-49*3600}]
 r=run({'units':u,'settles':[],'sales':[('G',now-3600)],'prices':{'G':300000},'rules':{},'gd':{},'now':now,'dry_run':True},kit)
 assert r['table'][0]['price']==220390
 u=[{'sku':'F1','kind':'food','cost':2000,'grade':'B','name':'x'}]
 assert run({'units':u,'settles':[],'sales':[],'prices':{},'rules':{},'gd':{},'now':now,'dry_run':True},kit)['table'][0]['price']>=2310
