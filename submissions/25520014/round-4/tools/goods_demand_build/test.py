import time, json
from datetime import datetime, timezone

def test(run, kit):
    now = time.time()
    iso = datetime.fromtimestamp(now - 600, timezone.utc).isoformat()
    led = [
        {'seq': 1, 'ts': now - 9999, 'kind': 'join', 'data': {'name': 'S', 'role': 'shop', 'pubkey': '0xAAA', 'url': 'u1'}},
        {'seq': 2, 'ts': now - 9999, 'kind': 'join', 'data': {'name': 'T', 'role': 'shop', 'pubkey': '0xBBB', 'url': 'u2'}},
        {'seq': 3, 'ts': now - 5000, 'kind': 'supply', 'data': {'shop': 'S', 'sku': 'GX0000001', 'qty': 1, 'total': 200000}},
    ]
    board = {'shops': [{'name': 'S', 'rank': None}, {'name': 'T', 'rank': 2}]}
    txs = {'0xaaa': [
        {'hash': '0x1', 'from': {'hash': '0xCUSTOMER'}, 'to': {'hash': '0xAAA'}, 'value': str(300000 * 10 ** 15), 'timestamp': iso},
        {'hash': '0x2', 'from': {'hash': '0xBBB'}, 'to': {'hash': '0xAAA'}, 'value': str(300000 * 10 ** 15), 'timestamp': iso},
    ]}
    r = run({'test_ledger': led, 'test_board': board, 'test_txs': txs}, kit)
    assert r['ok'] and r['sales'] == 1, r
    d = json.load(open('test_goods_demand.json'))
    assert 'generated_kst' in d
    v = d['skus']['GX0000001']
    assert abs(v['median_price'] - 303242) <= 1, v
    for f in ('name', 'kind', 'sales_48h', 'sales_6h', 'median_price', 'median_price_6h', 'last_price', 'last_sale_kst', 'shops'):
        assert f in v, f
