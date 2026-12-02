def test(run, kit):
    r=run({'test_case':dict(n=60,cat=30,segments=[(1.0,1200)],ours=5,market=10,sellers=2,price=10000,cost=6500,shelf=48,stock=0)},kit)
    assert r['q']>=1, r
    z=run({'test_case':dict(n=60,cat=30,segments=[(1.0,1200)],ours=5,market=10,sellers=2,price=5000,cost=6500,shelf=48,stock=0)},kit)
    assert z['q']==0, z
    return True
