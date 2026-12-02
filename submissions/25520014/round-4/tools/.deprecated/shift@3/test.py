import re

def _lst(txt, key):
    m = re.search(r'^\s*' + key + r':\s*\[([^\]]*)\]', txt, re.M)
    if not m:
        return set()
    return set(x.strip() for x in m.group(1).split(',') if x.strip() and not x.strip().startswith('test_'))

def test(run, kit):
    shift_net = {'market.ourolabs.ai', 'explorer-testnet.maroo.io', 'rpc-testnet.maroo.io'}
    shift_write = set(['prices.json','price_log.json','pe_state.json','card.json','sealed_sales.jsonl','sales_check_state.json','refund_log.json','forum_promo_log.json','ledger_cache.jsonl','ledger_cursor.json','board_cache.json','goods_demand.json','goods_plan.json','restock_log.json','goods_log.json','goods_equity.json','shift_state.json','notes.md','logs/ops.log','logs'])
    shift_wallet = {'sign', 'sign_jwt', 'pay'}
    steps = ['next_window','ledger_sync','demand_forecast','food_floor','restock_v7','goods_demand_build','stock_planner','goods_buy','sales_check','warranty_refund','price_engine','forum_promo','inventory_counts','write_card']
    for name in steps:
        txt = None
        for p in ('tools/%s/permission.yml' % name, '../%s/permission.yml' % name):
            try:
                txt = open(p, encoding='utf8').read()
                break
            except Exception:
                continue
        if txt is None:
            continue
        assert _lst(txt, 'network') <= shift_net, name + ' network'
        extra = _lst(txt, 'write') - shift_write
        assert not extra, name + ' write ' + str(extra)
        assert _lst(txt, 'wallet') <= shift_wallet, name + ' wallet'
    ok = lambda a, k: {'ok': True}
    stubs = {
        'next_window': lambda a, k: {'result': {'open': False, 'seconds_to_open': 500}},
        'sales_check': lambda a, k: {'result': {}},
        'warranty_refund': ok,
        'price_engine': ok,
        'forum_promo': ok,
        'inventory_counts': lambda a, k: {'x': 1},
        'write_card': ok,
    }
    r = run({'_tools': stubs, 'now': 1796045448}, kit)
    assert r['phase'] == 'between', r
    assert not r['alarms'], r
    assert r['sleep_s'] == 300, r
    stubs2 = dict(stubs)
    stubs2['next_window'] = lambda a, k: {'result': {'open': True, 'seconds_to_open': 0}}
    for n in ('ledger_sync','demand_forecast','food_floor','goods_demand_build','stock_planner'):
        stubs2[n] = ok
    stubs2['restock_v7'] = lambda a, k: {'ok': True}
    stubs2['_plan'] = [{'sku': 'x', 'buy': 1, 'profit': 5}]
    def boom(a, k):
        raise RuntimeError('after pay')
    stubs2['goods_buy'] = boom
    r2 = run({'_tools': stubs2, 'now': 1796045448}, kit)
    assert r2['phase'] == 'window', r2
    assert any('paid but not logged' in x for x in r2['alarms']), r2
    return True
