import time

def test(run, kit):
    cap = []

    class K:
        testing = True
        name = 'inextro'
        shop_url = 'http://x.test'
        market = 'http://m.test'

        def token(self, r):
            return 't'

        def address(self, r):
            return '0xabc'

        def sign_jwt(self, p, r):
            cap.append(dict(p))
            return 'jwt.' + str(len(cap))

    now = int(time.time())
    units = [{'sku': 'G1', 'product_name': '둥굴레차', 'grade': 'B', 'cost': 1000, 'unit_id': 'u1', 'expires_at': now + 86400 * 3, 'cert': 'c1'}]
    r = run({'text': '둥굴레차 주세요', '_units': units, '_llm': {'matches': [1], 'none': []}, 'claimed_from': 'b1', 'task_id': 't1'}, K())
    assert cap, 'nothing signed'
    p = cap[0]
    assert p.get('private') is True, p
    assert p['item'] == 'G1' and p['unit'] == 'u1' and p['price'] > 0 and p['shop'] == 'inextro' and p['cert'] == 'c1' and p['claim'] == 'B' and p['currency'] == 'credits'
    assert r['data']['checkout_jwt'] == 'jwt.1'
    assert r['reply'].endswith('결제: buy에 가게 이름 inextro만 넣으세요(결제서를 옮겨 적지 마세요).'), r['reply']
    cap.clear()
    r2 = run({'text': '김치 있나요', '_units': units, '_llm': {'matches': [], 'none': ['김치']}, 'claimed_from': 'b2'}, K())
    assert not cap and r2['reply'].startswith('none')
    cap.clear()
    opt_units = units + [{'sku': 'G2', 'product_name': '쌀', 'grade': 'A', 'cost': 2000, 'unit_id': 'u2', 'expires_at': now + 86400 * 5, 'cert': 'c2'}]
    r3 = run({'text': '쌀로 할게요', '_units': opt_units, '_last': {'ts': now, 'opts': [{'name': '쌀', 'unit': 'u2'}]}, 'claimed_from': 'b3'}, K())
    assert cap and cap[0]['unit'] == 'u2' and cap[0]['private'] is True
    assert 'options' not in r3['data']
    return True
