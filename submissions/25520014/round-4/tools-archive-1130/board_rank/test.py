def test(run, kit):
    s = {'shops': [{'name': 'a', 'rank': 1}, {'name': 'inextro', 'rank': 22}, {'name': 'c', 'rank': 3}]}
    r = run({'sample': s}, kit)
    assert r['found'] and r['rank'] == 22 and r['total'] == 3, r
    r2 = run({'sample': {'shops': [{'name': 'x'}, {'name': 'inextro'}]}}, kit)
    assert r2['rank'] == 2 and r2['rank_source'] == 'list_order', r2
    r3 = run({'sample': {'shops': [{'name': 'x', 'rank': 1}]}}, kit)
    assert r3['found'] is False and r3['total'] == 1, r3
