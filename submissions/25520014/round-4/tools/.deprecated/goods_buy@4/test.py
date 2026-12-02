import importlib.util, sys

def test(run, kit):
    r = run({}, kit)
    assert r.get('ok') is False
    assert 'required' in r.get('error', '')
    g = run.__globals__
    check = g['check']; stopped = g['goods_stopped']
    assert check(5000000, 400000, 400000, 900000, 3, 10000) is None
    assert check(5000000, 100000, 100000, 300000, 4, 10000) is not None
    assert check(5000000, 400000, 400000, 1200000, 3, 10000) is not None
    assert check(3050000, 100000, 100000, 100000, 1, 50000) is not None
    assert check(5000000, 250000, 250000, 700000, 2, 10000) is None
    assert stopped({'goods_stop': True, 'goods_stop_day': '2026-11-29'}, '2026-11-29') is True
    assert stopped({'goods_stop': True, 'goods_stop_day': '2026-11-29'}, '2026-11-30') is False
    assert stopped({}, '2026-11-29') is False
