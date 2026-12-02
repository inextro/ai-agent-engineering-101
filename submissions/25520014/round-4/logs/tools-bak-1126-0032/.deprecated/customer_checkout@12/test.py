def test(run,kit):
 g=run.__globals__;f=g['floor_price'];p=g['unit_price'];assert f(2245)==2478 and f(7514)==7800
 assert p({'cost':2245,'expires_at':1100},2875,1000)[0]==2478
 assert p({'cost':7514,'expires_at':2000},9182,1000)[0]==7800
 assert p({'cost':2245,'expires_at':50000},2875,1000)[0]==2875
 assert p({'cost':2000,'expires_at':29800},4000,1000)[0]==2800
 assert g['pick']('두부 있어요?', [{'unit_id':'x','product_name':'두부','expires_at':50000}],{},1000)[0]['unit_id']=='x'
 try:p({'expires_at':2000},3000,1000);assert False
 except (KeyError,ValueError):pass
