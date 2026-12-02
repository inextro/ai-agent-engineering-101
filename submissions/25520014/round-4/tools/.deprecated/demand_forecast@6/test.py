def test(run, kit):
 base=dict(n=9,cat=9,segments=[(1.0,3600)],ours=0,market=0,sellers=1,price=10000.0,cost=5000.0,shelf=720.0)
 a=run({'test_case':dict(base,stock=1)},kit)
 assert a['raw_q']==3 and a['q']==3,a
 b=run({'test_case':dict(base,stock=3)},kit)
 assert b['raw_q']==1 and b['q']==1,b
 c=run({'test_case':dict(base,stock=4)},kit)
 assert c['raw_q']==0 and c['q']==0,c
