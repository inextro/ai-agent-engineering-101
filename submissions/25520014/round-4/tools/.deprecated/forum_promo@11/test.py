def test(run,kit):
 now=1795880000
 g=lambda s,i,c:{'sku':s,'unit_id':i,'kind':'goods','cost':c,'grade':'B','product_name':'x'}
 f=lambda s,i:{'sku':s,'unit_id':i,'kind':'food','cost':2000,'grade':'A','expires_at':now+200000,'product_name':'y'}
 units=[g('G4e4eabdb','u1',400000),g('G0667d440','u2',300000),g('G7f82f04e','u3',200000),f('G159be1f8','f1'),f('G5c96ee78','f2'),f('G35745411','f3')]
 prices={'G4e4eabdb':444510,'G0667d440':344372,'G7f82f04e':241060,'G159be1f8':2950,'G5c96ee78':2875,'G35745411':4800}
 t=run({'units':units,'prices':prices,'now':now,'top':[]},kit)['text']
 assert '444,510' in t and '552,558' not in t
 assert '344,372' in t and '241,060' in t
 assert t.index('241,060')<160 and len(t)<240
 r=run({'fake429':{'wait':120}},kit)
 assert r['wait']==120
