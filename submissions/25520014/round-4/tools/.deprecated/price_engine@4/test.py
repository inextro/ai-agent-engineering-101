def test(run,kit):
 u=[{'sku':'F1','kind':'food','cost':2000,'grade':'B','name':'x'}]
 r=run({'units':u,'settles':[],'prices':{},'rules':{'food_default':0.95,'food_grade_c':0.90,'sku':{}},'gd':{},'now':1795919020,'dry_run':True},kit)
 p=[x for x in r['table'] if x['sku']=='F1'][0]['price']
 assert p>=2310, r
 return True
