def test(run, kit):
    r = run({'items': [{'keyword': '계란', 'qty': 2}, {'keyword': '생수', 'qty': 2}]}, kit)
    assert isinstance(r, dict)
    if 'plan' in r:
        assert r['dry_run'] is True
