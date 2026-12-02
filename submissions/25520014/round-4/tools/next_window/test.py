def test(run, kit):
    a = run({'body': {'now': 100, 'open': True, 'opens_at': 50, 'closes_at': 230}}, kit)
    assert a['max_sleep'] == 0
    b = run({'body': {'now': 100, 'open': False, 'opens_at': 500, 'closes_at': 680}}, kit)
    assert b['max_sleep'] == 415
    c = run({'body': {'now': 100, 'open': False, 'opens_at': 105, 'closes_at': 285}}, kit)
    assert c['max_sleep'] == 30
