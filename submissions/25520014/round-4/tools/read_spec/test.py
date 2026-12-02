def test(run, kit):
    r = run({}, kit)
    assert 'exists' in r
