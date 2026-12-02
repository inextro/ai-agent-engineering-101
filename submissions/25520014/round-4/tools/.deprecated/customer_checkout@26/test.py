def test(run, kit):
    r = run({'text': '안녕하세요', 'task_id': 't1', 'claimed_from': 'tester'}, kit)
    assert isinstance(r, dict), r
    assert 'reply' in r, r
    return True
