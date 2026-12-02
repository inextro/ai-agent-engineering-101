import json, math, time, statistics

def _read(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default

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

def _skus_in(o, acc):
    if isinstance(o, dict):
        s = o.get('sku')
        if isinstance(s, str):
            acc.append(s)
        for v in o.values():
            _skus_in(v, acc)
    elif isinstance(o, list):
        for v in o:
            _skus_in(v, acc)
    elif isinstance(o, str) and o.startswith('G') and len(o) == 9:
        acc.append(o)
    return acc

def run(args, kit):
    now = time.time()
    demand = args.get('test_demand')
    if demand is None:
        demand = _read('goods_demand.json', {}).get('skus', {})
    overrides = args.get('test_overrides')
    if overrides is None:
        overrides = _read('goods_overrides.json', {})
    supply = args.get('test_supply')
    held = args.get('test_held')
    quotes_log = args.get('test_quotes')
    sold = args.get('test_sold')
    if kit.testing or supply is not None:
        supply = supply or []
        held = held or {}
        quotes_log = quotes_log or {}
        sold = sold or {}
    else:
        import httpx
        tok = kit.token('shop')
        h = {'authorization': 'Bearer ' + tok}
        c = httpx.Client(base_url=kit.market, headers=h, timeout=30)
        held = {}
        try:
            inv = c.get('/api/inventory').json()
            units = inv.get('units', inv) if isinstance(inv, dict) else inv
            for u in units:
                s = u.get('sku')
                if s in demand or u.get('kind') == 'goods' or u.get('category') == 'goods':
                    held[s] = held.get(s, 0) + 1
        except Exception:
            held = {}
        supply = []
        mine_settles = []
        seq = int(args.get('start_seq', 30000))
        for _ in range(80):
            try:
                page = c.get('/api/ledger', params={'after': seq}).json()
            except Exception:
                break
            if not isinstance(page, list) or not page:
                break
            for e in page:
                seq = max(seq, e.get('seq', seq))
                if e.get('ts', 0) < now - 48 * 3600:
                    continue
                d = e.get('data', {})
                if e.get('kind') == 'supply':
                    supply.append({'sku': d.get('sku'), 'shop': d.get('shop'), 'qty': d.get('qty', 1),
                                   'total': d.get('total', 0), 'ts': e.get('ts')})
                elif e.get('kind') == 'settle' and d.get('shop') == kit.name:
                    mine_settles.append(d)
        sold = {}
        cutoff = now - 48 * 3600
        for d in mine_settles:
            for s in set(_skus_in(d, [])):
                sold[s] = sold.get(s, 0) + 1
        for r in _jsonl('sealed_sales.jsonl'):
            if r.get('ts', 0) >= cutoff:
                for s in set(_skus_in(r.get('data', {}), [])):
                    sold[s] = sold.get(s, 0) + 1
        quotes_log = {}
        for r in _jsonl('checkout_log.jsonl'):
            if r.get('ts', 0) >= cutoff and r.get('quotes'):
                for s in set(_skus_in(r.get('quotes'), [])):
                    quotes_log[s] = quotes_log.get(s, 0) + 1
    skus = set(demand.keys()) | set(held.keys())
    plan = {}
    for sku in sorted(skus):
        dm = demand.get(sku)
        if not dm:
            continue
        recs = [r for r in supply if r.get('sku') == sku]
        c24 = [r['total'] / max(r.get('qty', 1), 1) for r in recs if r.get('ts') is None or r['ts'] >= now - 24 * 3600]
        if not c24:
            plan[sku] = {'name': dm.get('name'), 'target': 0, 'held': held.get(sku, 0), 'buy': 0, 'why': 'no supply cost'}
            continue
        cost = statistics.median(c24)
        price = dm.get('median_price_6h') or min(dm.get('median_price') or 0, dm.get('last_price') or 0)
        s6 = dm.get('sales_6h', 0) or 0
        sellers = len(set(r.get('shop') for r in recs))
        share = 1.0 / (sellers + 1)
        q = quotes_log.get(sku, 0)
        sd = sold.get(sku, 0)
        conv = sd / max(q, 1)
        rate = s6 / 6.0 * share
        why = []
        if q >= 5 and conv < 0.15:
            rate *= 0.3
            why.append('ask-not-buy')
        hold_h = min(48, 1 / max(rate, 0.02))
        profit = price * 0.99 - 210 - cost - cost * 0.005 * hold_h
        if profit <= 0:
            target = 0
            why.append('profit<=0')
        else:
            target = min(3, int(math.floor(rate * 12 + 0.5)))
            if s6 >= 2 and target < 1:
                target = 1
        ov = overrides.get(sku, {}).get('max') if isinstance(overrides.get(sku), dict) else None
        if ov is not None and target > ov:
            target = ov
            why.append('override max %s' % ov)
        hd = held.get(sku, 0)
        plan[sku] = {'name': dm.get('name'), 'target': target, 'held': hd, 'buy': max(0, target - hd),
                     'price': round(price), 'cost': round(cost), 'profit': round(profit),
                     'rate_per_h': round(rate, 3), 'conv': round(conv, 3), 'why': ','.join(why) or 'ok'}
    out = {'generated_kst': time.strftime('%m-%d %H:%M', time.gmtime(now + 9 * 3600)), 'generated_ts': int(now), 'skus': plan}
    if not kit.testing:
        with open('goods_plan.json', 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    return out
