def test(run,kit):
 a={'sku':'Gab7c8b3d','qty':3,'sold_since_last':0,'median_6h':10000,'settles_6h':3,'test_now':1795600800,'test_log':[],'test_units':[]}
 assert run(a,kit)['first'] is True
 assert run(dict(a,qty=4),kit)['status']=='rejected'
 old=[{'sku':'Gab7c8b3d','t':1795597100,'total':10000,'tx_hash':'x'},{'sku':'G02f9f99c','t':1795597300,'total':20000,'tx_hash':'y'}]
 assert run(dict(a,test_log=old),kit)['reason']=='qty_exceeds_units_sold'
 r=run(dict(a,test_log=old,sold_since_last=3),kit)
 assert r['status']=='dry_run' and r['spent_today']==20000 and not r['first']
 assert run(dict(a,test_units=[{'sku':'Gab7c8b3d'}]),kit)['reason']=='qty_exceeds_units_sold'
