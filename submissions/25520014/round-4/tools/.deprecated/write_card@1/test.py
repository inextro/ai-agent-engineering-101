import json

def test(run, kit):
    r = run({}, kit)
    assert r['ok'] is True
    assert isinstance(r['card']['capabilities'], dict)
