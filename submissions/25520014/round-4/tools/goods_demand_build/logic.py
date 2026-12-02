import json, time, statistics
from datetime import datetime, timezone, timedelta
import httpx

KST = timezone(timedelta(hours=9))
EXPL = 'https://explorer-testnet.maroo.io/blockscout/api/v2/addresses/'

def _jsonl(path):
    out = []
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        pass
    return out

def _ts(s):
    try:
        return datetime.fromisoformat(str(s).replace('Z', '+00:00')).timestamp()
    except Exception:
        return 0

def run(args, kit):
    now = time.time()
    led = args.get('test_ledger')
    if led is None:
        led = _jsonl('ledger_cache.jsonl')
    board = args.get('test_board')
    if board is None:
        try:
            board = json.load(open('board_cache.json', encoding='utf-8'))
        except Exception:
            board = {}
    shops_b = board.get('shops') if isinstance(board, dict) else board
    shops_b = shops_b or []
    ranked = []
    for i, s in enumerate(shops_b):
        if isinstance(s, dict) and s.get('name'):
            rk = s.get('rank')
            if not isinstance(rk, (int, float)):
                rk = i + 1
            ranked.append((rk, s['name']))
    ranked.sort(key=lambda x: x[0])
    watch = [n for _, n in ranked[:10]]
    if kit.name not in watch:
        watch.append(kit.name)
    wallet = {}
    shopw = set()
    url2name = {}
    supply = []
    settles = []
    names = {}
    for e in led:
        k = e.get('kind')
        d = e.get('data') or {}
        if k == 'join' and d.get('role') == 'shop' and d.get('pubkey'):
            wallet[d.get('name')] = d['pubkey'].lower()
            shopw.add(d['pubkey'].lower())
            if d.get('url'):
                url2name[d['url']] = d.get('name')
        elif k == 'supply' and e.get('ts', 0) >= now - 72 * 3600:
            supply.append({'shop': d.get('shop'), 'sku': d.get('sku'), 'unit': (d.get('total') or 0) / max(d.get('qty') or 1, 1)})
        elif k == 'settle':
            if d.get('sku') and d.get('name'):
                names[d['sku']] = d['name']
            if e.get('ts', 0) >= now - 48 * 3600:
                settles.append((e.get('ts', 0), d))
    sales = {}
    def add(sku, name, price, ts, shop):
        r = sales.setdefault(sku, {'name': name, 'p': [], 'shops': set()})
        if name and not r['name']:
            r['name'] = name
        r['p'].append((ts, price))
        r['shops'].add(shop)
    seen_tx = set()
    for ts, d in settles:
        amt = d.get('amount') or 0
        sku = d.get('sku') or d.get('item')
        if amt >= 30000 and sku:
            if d.get('tx_hash'):
                seen_tx.add(d['tx_hash'].lower())
            add(sku, d.get('name'), amt, ts, url2name.get(d.get('shop'), d.get('shop')))
    txs = args.get('test_txs')
    started = time.time()
    cutoff = now - 48 * 3600
    client = None if txs is not None else httpx.Client(timeout=20)
    for name in watch:
        w = wallet.get(name)
        if not w:
            continue
        items = []
        if txs is not None:
            items = txs.get(w, [])
        else:
            params = {}
            for _ in range(20):
                if time.time() - started > 140:
                    break
                try:
                    j = client.get(EXPL + w + '/transactions', params=params).json()
                except Exception:
                    break
                page = j.get('items') or []
                items.extend(page)
                nxt = j.get('next_page_params')
                if not nxt or not page or _ts(page[-1].get('timestamp')) < cutoff:
                    break
                params = nxt
        cands = [s for s in supply if s['shop'] == name and s['unit'] > 0]
        for t in items:
            try:
                to = ((t.get('to') or {}).get('hash') or '').lower()
                frm = ((t.get('from') or {}).get('hash') or '').lower()
                tsv = _ts(t.get('timestamp'))
                if to != w or frm in shopw or tsv < cutoff:
                    continue
                if (t.get('hash') or '').lower() in seen_tx:
                    continue
                cr = int(t.get('value') or 0) / 10 ** 15
                if cr < 30000:
                    continue
                price = (cr + 210) / 0.99
                best = None
                for s in cands:
                    if s['unit'] < price <= 2.5 * s['unit']:
                        dist = abs(price / s['unit'] - 1.35)
                        if best is None or dist < best[0]:
                            best = (dist, s['sku'])
                if best:
                    add(best[1], None, price, tsv, name)
            except Exception:
                continue
    out = {}
    for sku, r in sales.items():
        ps = sorted(r['p'])
        allp = [p for _, p in ps]
        p6 = [p for t, p in ps if t >= now - 6 * 3600]
        out[sku] = {
            'name': r['name'] or names.get(sku) or sku,
            'kind': 'goods',
            'sales_48h': len(allp),
            'sales_6h': len(p6),
            'median_price': int(statistics.median(allp)),
            'median_price_6h': int(statistics.median(p6)) if p6 else None,
            'last_price': int(ps[-1][1]),
            'last_sale_kst': datetime.fromtimestamp(ps[-1][0], KST).strftime('%m-%d %H:%M'),
            'shops': sorted(str(x) for x in r['shops']),
        }
    res = {'generated_kst': datetime.fromtimestamp(now, KST).strftime('%Y-%m-%d %H:%M KST'), 'skus': out}
    path = 'test_goods_demand.json' if kit.testing else 'goods_demand.json'
    json.dump(res, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return {'ok': True, 'skus': len(out), 'sales': sum(v['sales_48h'] for v in out.values()), 'watch': watch}
