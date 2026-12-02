def test(run,kit):
 r=run({'test_limits':{'has_file':True,'balance':2800000,'cost':50000}},kit);assert r['balance_allowed']
 r=run({'test_limits':{'has_file':False,'balance':2800000,'cost':50000}},kit);assert not r['balance_allowed']
 r=run({'test_limits':{'has_file':True,'stock':300000,'cost':20000}},kit);assert r['stock_allowed']
 r=run({'test_limits':{'has_file':False,'stock':300000,'cost':20000}},kit);assert not r['stock_allowed']
 assert run({'test_balance':True},kit)['balance']==2800000
 e=run({'test_http':True},kit)['error'];assert '404' in e and '/api/missing' in e
