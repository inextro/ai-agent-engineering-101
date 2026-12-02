def test(run, kit):
    r = run({'path': '../x'}, kit)
    assert r.get('error') == 'bad_path'
    r = run({'path': 'nonexistent_file.txt'}, kit)
    assert 'error' in r
