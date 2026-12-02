def test(run,kit):
 g=run.__globals__;p=g['unit_price'];assert p(2245,2875,100)[0]==2478;assert p(7514,9182,100)[0]==7800;assert p(2000,4000,8*3600)[0]==2800;assert p(None,4000,100)[0] is None
 rows,by=g['build']([{'sku':'x','unit_id':'late','cost':3565,'expires_at':90000},{'sku':'x','unit_id':'early','cost':2245,'expires_at':2000}],{'x':2875},1000);assert by[0]['price_now']==2478 and rows[0]['unit']=='early'
