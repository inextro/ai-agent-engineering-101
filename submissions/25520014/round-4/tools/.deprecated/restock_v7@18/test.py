def test(run, kit):
 for a in ({}, {'items':[{'sku':'X','q':1,'cost':100,'price':1000}], 'dry_run':False}, {'dry_run':True}):
  r=run(a,kit)
  assert r['status']=='rejected' and r['payment_attempted'] is False
 return True
