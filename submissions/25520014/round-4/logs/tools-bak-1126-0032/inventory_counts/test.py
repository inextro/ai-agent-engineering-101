def test(run, kit):
    out=run({},kit)
    assert out['total'] >= 1
    assert all(x['qty'] >= 1 for x in out['counts'])
