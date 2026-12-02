def test(run,kit):
 now=1795781000
 def U(sku,uid,grade,hours,cost,name):
  return {'sku':sku,'unit_id':uid,'grade':grade,'expires_at':now+int(hours*3600),'cost':cost,'name':name}
 units=[U('G159be1f8','u1','B',60,1262,'취나물'),U('G5c96ee78','u2','B',60,1900,'두부'),U('G35745411','u3','C',2,4829,'시금치'),U('Ga6acb15a','u4','B',30,2730,'무동치미'),U('G8a95d20e','u5','B',80,6219,'구운계란')]
 top=['G159be1f8','G5c96ee78']
 a=run({'units':units,'now':now,'top':top,'rotation':0},kit)['text']
 assert a and len(a)<240
 b=run({'units':units,'now':now,'top':top,'rotation':1},kit)['text']
 assert b and len(b)<240
 fa=a.replace('[inextro 동네가게·KST] ','').split(' / ')[0]
 fb=b.replace('[inextro 동네가게·KST] ','').split(' / ')[0]
 assert fa!=fb,(fa,fb)
 r=run({'fake429':{'wait':120}},kit)
 assert r['posted'] is False and r['wait']==120
 return 'ok'
