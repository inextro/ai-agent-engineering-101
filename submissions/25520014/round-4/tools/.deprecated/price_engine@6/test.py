def test(run,kit):
 now=1800000000.0
 units=[{'sku':'GX','kind':'goods','cost':100000,'supplied_at':now-49*3600,'grade':'B','name':'x','unit_id':'g1'},{'sku':'F1','kind':'food','cost':2000,'grade':'B','name':'f','unit_id':'f1','expires_at':now+3*3600},{'sku':'F2','kind':'food','cost':2000,'grade':'B','name':'f2','unit_id':'f2','expires_at':now+40*3600}]
 r=run({'units':units,'settles':[],'sales':[],'prices':{},'rules':{},'gd':{},'now':now,'dry_run':True},kit)
 t={x['sku']:x for x in r['table']}
 assert t['GX']['price']==95210,t['GX']
 assert t['GX']['floor']==85000
 assert t['F1']['units']['f1']<t['F1']['price']
 assert t['F2']['units']=={}
 assert t['F2']['price']>=int(2000*1.05+210)
