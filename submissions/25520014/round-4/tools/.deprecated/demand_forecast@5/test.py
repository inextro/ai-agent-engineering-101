def test(run,kit):
 s={'S%d'%i:100-i for i in range(25)}
 r=run({'rank_case':s},kit)
 assert len(r)==20 and r['S0']==1 and r['S1']==2 and 'S20' not in r and 'S24' not in r
 c=dict(n=60,cat=10,segments=[(1.0,7200)],ours=0,market=0,sellers=1,price=10000,cost=5000,shelf=120,stock=0)
 assert run({'test_case':c},kit)['q']>=1
 c2=dict(c,n=55,shelf=200)
 assert run({'test_case':c2},kit)['q']>=1
 return True
