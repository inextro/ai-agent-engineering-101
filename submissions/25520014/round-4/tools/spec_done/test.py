def test(run, kit):
    r = run({'n': 999, 'result': 'x'}, kit)
    assert 'ok' in r
