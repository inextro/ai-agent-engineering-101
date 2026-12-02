import os

def test(run, kit):
    for n in ('test_ledger_cache.jsonl', 'test_ledger_cursor.json', 'test_board_cache.json'):
        if os.path.exists(n):
            os.remove(n)
    pages = [[{'seq': 1, 'kind': 'join'}, {'seq': 2, 'kind': 'settle'}], [{'seq': 3, 'kind': 'supply'}]]
    a = run({'pages': pages, 'board': {'shops': []}}, kit)
    assert a['added'] == 3 and a['last_seq'] == 3, a
    b = run({'pages': pages, 'board': {'shops': []}}, kit)
    assert b['added'] == 0, b
    assert len(open('test_ledger_cache.jsonl').read().strip().split('\n')) == 3
    assert os.path.exists('test_board_cache.json')
