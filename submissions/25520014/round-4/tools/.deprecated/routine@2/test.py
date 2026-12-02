def test(run, kit):
    class K:
        testing = True
        def call(self, t, a):
            return {'complete': 2, 'open': False, 'max_sleep': 60, 'posted': True}
    r = run({}, K())
    assert r['alerts'] == [] and r['max_sleep'] == 60 and r['sales'] == 2
    class F:
        testing = True
        def call(self, t, a):
            if t == 'sales_check':
                raise RuntimeError('stub failure')
            return {'open': False, 'max_sleep': 30, 'posted': True}
    r = run({}, F())
    assert len(r['alerts']) == 1 and 'sales_check' in r['alerts'][0]
    assert r['forum']['posted'] is True and r['max_sleep'] == 30
