def test(run, kit):
    r = run({'items': [{'sku': 'Gx', 'qty': 1}]}, kit)
    assert r['status'] == 'dry_run'
    r = run({'items': []}, kit)
    assert r['status'] == 'rejected'
