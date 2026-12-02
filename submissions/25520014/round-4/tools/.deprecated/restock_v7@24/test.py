def test(run,kit):
 r=run({'test_limits':{'has_file':True,'balance':2800000,'cost':50000}},kit)
 assert r['balance_allowed'] is True
 r=run({'test_limits':{'has_file':False,'balance':2800000,'cost':50000}},kit)
 assert r['balance_allowed'] is False
 r=run({'test_limits':{'has_file':True,'stock':300000,'cost':20000}},kit)
 assert r['stock_allowed'] is True
 r=run({'test_limits':{'has_file':False,'stock':300000,'cost':20000}},kit)
 assert r['stock_allowed'] is False
