def test(run, kit):
    r = run({'path': '/.well-known/agent-card.json', 'max_chars': 500}, kit)
    assert isinstance(r, dict)
