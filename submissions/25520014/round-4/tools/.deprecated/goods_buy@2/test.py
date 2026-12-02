def test(run, kit):
    r = run({}, kit)
    assert r.get('ok') is False
    assert 'required' in r.get('error', '')
