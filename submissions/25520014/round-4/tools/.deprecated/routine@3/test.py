def test(run, kit):
    class K:
        testing = True
        def call(self, t, a):
            return {'complete': 2, 'open': False, 'seconds_to_open': 45, 'max_sleep': 60, 'posted': True}
    r = run({}, K())
    assert r['alerts'] == [] and r['max_sleep'] == 60 and r['sales'] == 2
    assert r['window']['opens_in'] == 45 and r['forum']['posted'] is True
    class F:
        testing = True
        def call(self, t, a):
            if t == 'sales_check':
                raise RuntimeError('stub failure')
            return {'open': False, 'seconds_to_open': 20, 'max_sleep': 30, 'posted': True}
    r = run({}, F())
    assert len(r['alerts']) == 1 and 'sales_check' in r['alerts'][0]
    assert r['forum']['posted'] is True and r['max_sleep'] == 30
