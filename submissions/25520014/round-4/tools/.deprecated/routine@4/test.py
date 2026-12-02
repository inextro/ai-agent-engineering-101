def test(run, kit):
    class K:
        testing=True
    r=run({},K())
    assert r['window']['opens_in']==60 and r['max_sleep']==75
    assert r['alerts']
