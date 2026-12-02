def test(run,kit):
 now=1000000;far=now+200000
 def U(sku,uid,g,e,name):return {'sku':sku,'unit_id':uid,'grade':g,'expires_at':e,'cost':1000,'product_name':name}
 units=[U('GX','1','C',far,'가나'),U('GY','2','B',far,'다라'),U('GZ','3','C',now+7200,'마바'),U('GW','4','A',far,'사아')]
 t=run({'units':units,'now':now,'top':['GX','GY']},kit)['text']
 body=t.split('] ',1)[1].split(' / ')
 assert body[0].startswith('다라 B등급'),t
 assert body[1].startswith('마바 C등급'),t
 assert len(t)<240
 t2=run({'units':units,'now':now,'top':['GX']},kit)['text']
 assert not t2.split('] ',1)[1].startswith('가나'),t2
