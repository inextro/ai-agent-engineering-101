import json
def test(run, kit):
    now = 1000000
    def fu(i, sku, cost, left):
        return {'unit': 'u%d' % i, 'sku': sku, 'name': 'n' + sku, 'kind': 'food', 'cost': cost, 'grade': 'B', 'expires_at': now + left}
    units = [fu(1, 'G35745411', 3000, 100000), fu(2, 'G159be1f8', 1200, 100000), fu(3, 'Ga6acb15a', 4600, 100000), fu(4, 'G0746760c', 1300, 100000),
             {'unit': 'u9', 'sku': 'G4e4eabdb', 'name': 'fridge', 'kind': 'goods', 'cost': 294080, 'grade': 'B', 'expires_at': None}]
    r = run({'units': units, 'now': now, 'top': ['G35745411']}, kit)
    t = r['text']
    assert t is not None
    assert len(t) < 240
    assert t.startswith('[inextro 동네가게·KST] 삼성냉장고 B ')
    r2 = run({'fake429': {'wait': 12}}, kit)
    assert r2['wait'] == 12
