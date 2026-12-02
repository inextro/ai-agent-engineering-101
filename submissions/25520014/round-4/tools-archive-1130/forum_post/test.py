def test(run, kit):
    t = '[inextro 동네가게] 테스트 본문'
    out = run({'text': t}, kit)
    assert out['ok'] is True
    assert out.get('dry_run') is True
    assert out['body']['text'] == t
    assert 'thread' not in out['body']
    bad = run({'text': ''}, kit)
    assert bad['ok'] is False
    long = run({'text': 'x' * 2001}, kit)
    assert long['ok'] is False
