def test(run,kit):
 base=dict(n=50,cat=8,segments=[(1.0,7200)],ours=0,market=0,sellers=3,price=1000.0,cost=600.0,shelf=200.0,stock=0)
 r=run({'test_case':base},kit)
 assert r['share']>0 and abs(r['share']-0.5/3)<1e-9,r
 assert r['q']>=1,r
 r2=run({'test_case':dict(base,shelf=20.0)},kit)
 assert r2['cr']<r['cr'],(r,r2)
 r3=run({'test_case':dict(base,price=700.0)},kit)
 assert r3['q']==0,r3
 r4=run({'test_case':dict(base,stock=50)},kit)
 assert r4['q']==0,r4
 return True
