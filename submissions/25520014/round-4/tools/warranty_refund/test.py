def test(run, kit):
    from unittest.mock import patch, Mock
    from pathlib import Path
    s = {'o1': {'order': 'o1', 'shop': 'https://old-shop.invalid/', 'amount': 1000, 'warranty_hours': 72, 'tx_hash': '0xab'}, 'o2': {'order': 'o2', 'amount': 500, 'warranty_hours': 72, 'tx_hash': '0xcd'}, 'o3': {'order': 'o3', 'amount': 500, 'warranty_hours': None, 'tx_hash': '0xef'}}
    a = {'broken': [{'order': 'o1', 'hours_after_sale': 10}, {'order': 'o1', 'hours_after_sale': 10}, {'order': 'o2', 'hours_after_sale': 100}, {'order': 'o3', 'hours_after_sale': 1}, {'order': 'ox', 'hours_after_sale': 1}], 'sealed': s, 'payer': '0x' + '1' * 40, 'log': []}
    r = run(a, kit)['refunds']
    assert r[0].get('refunded') == 1000, r
    assert sum('refunded' in x for x in r) == 1, r
    a['log'] = [{'order': 'o1'}]
    assert all('refunded' not in x for x in run(a, kit)['refunds'])
    for code in (403, 404):
        with patch.object(Path, 'read_text', side_effect=FileNotFoundError), patch('httpx.get', return_value=Mock(status_code=code)):
            r = run({'broken': [{'order': 'foreign', 'hours_after_sale': 1}], 'payer': '0x' + '1'*40, 'log': []}, kit)['refunds']
            assert r == [{'order': 'foreign', 'skip': 'not ours or no data'}], r
    return True
