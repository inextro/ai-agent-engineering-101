def test(run, kit):
    f=run.__globals__['unit_price']
    now=1000000
    assert f({'cost':10000,'kind':'food','expires_at':now+14400},1000,now)[0]==10710
    assert f({'cost':10000,'kind':'food','expires_at':now+14399},1000,now)[0]==400
    assert f({'cost':10000,'kind':'food','expires_at':now+50000},1000,now)[0]==10710
    assert f({'cost':10000,'kind':'goods','supplied_at':now-3600},1000,now)[0]==10360
    assert run.__globals__['_source'].count("'private':True")>=1
