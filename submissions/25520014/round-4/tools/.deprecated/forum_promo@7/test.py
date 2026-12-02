def test(run, kit):
    now=1000000
    def U(i,sku,name,g,left,cost=3000):
        return {'sku':sku,'unit_id':'u%d'%i,'product_name':name,'grade':g,'expires_at':now+left,'cost':cost}
    units=[U(1,'G35745411','시금치 국산 300g 특품','B',90000),
           U(2,'Ga6acb15a','무동치미 2kg 매운맛','C',80000),
           U(3,'G159be1f8','취나물 건조 200g','B',70000),
           U(4,'G5c96ee78','두부 순두부 300g 10개','A',60000),
           U(5,'G8226420d','샐러드채소 믹스 대용량','C',15000),
           U(6,'G81ed2825','몽베스트 생수 330mLx20병','B',100000),
           U(7,'G058e77d0','황금사과 5kg 선물세트','B',120000)]
    r=run({'units':units,'now':now,'top':['G35745411','G81ed2825','G159be1f8'],'rotation':0},kit)
    t=r['text']
    assert t and len(t)<240, t
    pre='[inextro 동네가게·KST] '
    assert t.startswith(pre), t
    parts=t[len(pre):].split(' / ')
    assert 4<=len(parts)<=6, parts
    assert len(pre+' / '.join(parts[:4]))<=160, t
    assert ' B ' in parts[0] or ' A ' in parts[0], parts[0]
    assert '샐러드채소' in parts[1], parts
    assert all(len(p.split(' ')[0])<=12 and '원' in p and '~' in p for p in parts), parts
    r=run({'units':units,'now':now,'top':[],'rotation':1},kit)
    assert r['text'] is None or 4<=len(r['text'].split(' / '))<=6, r
    r=run({'units':units[:2],'now':now,'top':[]},kit)
    assert r['text'] is None, r
