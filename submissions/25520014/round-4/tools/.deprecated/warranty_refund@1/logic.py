import json, time
from pathlib import Path
import httpx
CREDIT_WEI = 10**15
def _log_load(args):
    if 'log' in args: return args['log']
    try: return json.loads(Path('refund_log.json').read_text(encoding='utf-8'))
    except Exception: return []
def _find_broken(args, kit, h):
    if 'broken' in args: return args['broken']
    out = []
    r = httpx.get(kit.market + '/api/ledger', headers=h, timeout=30)
    r.raise_for_status(); b = r.json()
    items = b if isinstance(b, list) else (b.get('events') or b.get('entries') or b.get('ledger') or [])
    for e in items:
        if not isinstance(e, dict): continue
        d = e.get('data') if isinstance(e.get('data'), dict) else e
        if 'hours_after_sale' in d and d.get('order'):
            out.append(d)
    return out
def _sealed(order, args, kit, h):
    if 'sealed' in args: return args['sealed'].get(order)
    try:
        for ln in Path('sealed_sales.jsonl').read_text(encoding='utf-8').splitlines():
            try: j = json.loads(ln)
            except Exception: continue
            d = j.get('data') or {}
            if d.get('order') == order and d.get('amount') is not None: return d
    except Exception: pass
    try:
        r = httpx.get(kit.market + '/api/ledger/sealed', params={'order': order}, headers=h, timeout=30)
        if r.status_code == 200:
            b = r.json()
            if isinstance(b, list): b = b[0] if b else {}
            return b.get('data', b) if isinstance(b, dict) else None
    except Exception: pass
    return None
def _payer(tx, args):
    if 'payer' in args: return args['payer']
    r = httpx.post('https://rpc-testnet.maroo.io', json={'jsonrpc': '2.0', 'id': 1, 'method': 'eth_getTransactionByHash', 'params': [tx]}, timeout=30)
    return (r.json().get('result') or {}).get('from')
def run(args, kit):
    h = {'authorization': 'Bearer ' + kit.token('shop')}
    log = _log_load(args)
    done = {x.get('order') for x in log}
    res = []
    for b in _find_broken(args, kit, h):
        o = b.get('order')
        if not o or o in done: continue
        s = _sealed(o, args, kit, h)
        if not s: res.append({'order': o, 'skip': 'not ours or no data'}); continue
        if s.get('shop') and kit.shop_url and s['shop'].rstrip('/') != kit.shop_url.rstrip('/'):
            res.append({'order': o, 'skip': 'not ours'}); continue
        w = s.get('warranty_hours')
        if not w or float(b.get('hours_after_sale', 1e9)) > float(w):
            res.append({'order': o, 'skip': 'out of warranty'}); continue
        payer = _payer(s.get('tx_hash'), args)
        if not payer:
            res.append({'order': o, 'skip': 'payer not found'}); continue
        amt = int(s['amount'])
        tx = kit.pay(payer, amt * CREDIT_WEI, '0x', role='shop')
        log.append({'order': o, 'amount': amt, 'tx': tx, 'time': int(time.time()), 'to': payer})
        done.add(o)
        if 'log' not in args: Path('refund_log.json').write_text(json.dumps(log, ensure_ascii=False), encoding='utf-8')
        res.append({'order': o, 'refunded': amt, 'tx': tx, 'to': payer})
    return {'refunds': res}
