def test(run,kit):
 r=run({},kit)
 assert 'village' in r and all(k in r['village'] for k in ('day','weekday','part','weather','market_day','payday','wanting_to_come'))
 assert 'windows' in r and 'signals' in r and 'held' in r
 assert not any('2시간 넘게' in s for s in r['signals'])
