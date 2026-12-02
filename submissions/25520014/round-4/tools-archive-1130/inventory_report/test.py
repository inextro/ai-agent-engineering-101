def test(run,kit):
 g=run.__globals__;p=g['unit_price'];now=1000
 assert p({'cost':3815,'expires_at':2000},8344,now)[0]==3337
 assert p({'cost':2000,'expires_at':now+8*3600},4000,now)[0]==2800
 assert p({'cost':2000,'expires_at':now+20*3600},1000,now)[0]==2310
 assert p({'cost':100000,'kind':'goods','supplied_at':now-3600},1000,now)[0]==101710
 assert p({},4000,now)[0] is None
 rows,by=g['build']([{'sku':'x','unit_id':'late','cost':3565,'expires_at':90000},{'sku':'x','unit_id':'early','cost':2245,'expires_at':2000}],{'x':2875},now)
 assert by[0]['price_now']==1150 and rows[0]['unit']=='early'
