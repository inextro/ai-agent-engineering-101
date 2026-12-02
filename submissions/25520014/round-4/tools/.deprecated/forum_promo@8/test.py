def test(run, kit):
 now=1795704035
 def U(i,sku,h,g,cost,name):
  return {'unit_id':i,'sku':sku,'expires_at':now+int(h*3600),'grade':g,'cost':cost,'name':name}
 units=[U('a','Gab7c8b3d',90,'B',4650,'한계란20구'),
  U('b','G8226420d',3,'C',4255,'x'),
  U('c','G8a95d20e',1,'C',3483,'x'),
  U('d','G35745411',50,'B',4034,'x'),
  U('e','G159be1f8',50,'B',1262,'x')]
 for rot in (0,3):
  out=run({'units':units,'now':now,'top':['Gab7c8b3d'],'rotation':rot,'prices':{}},kit)
  t=out['text']
  parts=t.replace('[inextro 동네가게·KST] ','').split(' / ')
  assert '구운계란' in parts[1],t
  assert '한계란' in parts[0],t
  assert len(t)<240,t
