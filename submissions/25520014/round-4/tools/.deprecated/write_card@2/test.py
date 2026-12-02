def test(run,kit):
    now=1000000;far=now+200000
    def U(s,g,e,n):return {'sku':s,'grade':g,'expires_at':e,'product_name':n}
    units=[U('GA','B',far,'계란'),U('GA','B',far,'계란'),U('GB','C',far,'취나물'),U('GC','B',now-5,'만료품')]
    r=run({'units':units,'top':['GB','GA'],'now':now},kit)
    d=r['card']['description']
    assert d.startswith('진열 3개 · 취나물·계란'),d
    assert '만료품' not in d,d
    assert isinstance(r['card']['capabilities'],dict)
