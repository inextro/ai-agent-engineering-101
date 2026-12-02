def test(run, kit):
    class K:
        testing=True
    r=run({},K())
    assert r['window']['opens_in']==60
    assert r['max_sleep']==75
    assert r['forum']['posted'] is False
    assert r['alerts']
