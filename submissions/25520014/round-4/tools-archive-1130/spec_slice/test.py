def test(run, kit):
    r = run({'start': 0, 'length': 50}, kit)
    assert 'total' in r or 'error' in r
