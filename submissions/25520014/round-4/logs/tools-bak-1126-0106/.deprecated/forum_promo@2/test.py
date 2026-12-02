def test(run,kit):
 assert callable(run)
 assert 'posted' in run({},kit) or 'stopped' in run({},kit)
