import httpx, json, time, math

def load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d

def save(p, o):
    try:
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False)
    except Exception:
        pass

def log(e):
    l = load('restock_log.json', [])
    if not isinstance(l, list):
        l = []
    e['t'] = int(time.time())
    l.append(e)
    save('restock_log.json', l[-300:])

def resolve(cat, it):
    if it.get('sku'):
        info = next((c for c in cat if c.get('sku') == it['sku']), {})
        return it['sku'], info
    kw = str(it.get('keyword', '')).strip()
    hint = str(it.get('category_hint', ''))
    if not kw:
        return None, None
    food = [c for c in cat if c.get('kind') == 'food' and kw in str(c.get('name', ''))]
    m = [c for c in food if hint and hint in str(c.get('category', ''))] or food
    if not m:
        return None, None
    m.sort(key=lambda c: c.get('list_price') or 10**12)
    return m[0]['sku'], m[0]

def run(args, kit):
    t0 = time.time()
    hard_end = t0 + 168
    base = kit.market.rstrip('/')
    H = {'authorization': 'Bearer ' + kit.token('shop'), 'content-type': 'application/json'}
    max_total = int(args.get('max_total', 150000))
    markup = float(args.get('markup', 1.25))
    with httpx.Client(timeout=20) as c:
        try:
            cat = c.get(base + '/api/catalog').json()
        except Exception as ex:
            return {'error': 'catalog', 'detail': str(ex)}
        if isinstance(cat, dict):
            cat = cat.get('items', cat.get('catalog', []))
        plan = []
        for it in args.get('items', []):
            sku, info = resolve(cat, it)
            plan.append({'req': it, 'sku': sku, 'name': (info or {}).get('name'), 'list_price': (info or {}).get('list_price'), 'shelf_hours': (info or {}).get('shelf_hours'), 'qty': max(1, min(20, int(it.get('qty', 2))))})
        if kit.testing or args.get('dry_run'):
            return {'dry_run': True, 'plan': plan}
        w = c.get(base + '/api/restock').json()
        off = float(w.get('now', time.time())) - time.time()
        snow = lambda: time.time() + off
        if not w.get('open'):
            wait = float(w.get('opens_at', 0)) - snow()
            if 0 < wait <= 90:
                time.sleep(wait + 1)
                w = c.get(base + '/api/restock').json()
                off = float(w.get('now', time.time())) - time.time()
            if not w.get('open'):
                return {'status': 'closed', 'window': w, 'plan': plan}
        closes = float(w.get('closes_at', snow() + 180))
        results = []
        last_q = 0.0
        prices = load('prices.json', {})
        if not isinstance(prices, dict):
            prices = {}
        for p in plan:
            sku, qty = p['sku'], p['qty']
            if not sku:
                results.append({'req': p['req'], 'status': 'no_sku'}); continue
            q = None
            while True:
                gap = last_q + 10.5 - time.time()
                if gap > 0:
                    time.sleep(gap)
                if snow() > closes - 2 or time.time() > hard_end - 45:
                    q = None; break
                q = c.post(base + '/api/supply', headers=H, json={'sku': sku, 'qty': qty})
                last_q = time.time()
                if q.status_code == 429:
                    try:
                        d = float(q.json().get('wait', 10))
                    except Exception:
                        d = 10
                    if time.time() + d > hard_end - 45 or snow() + d > closes - 2:
                        q = None; break
                    time.sleep(max(0.5, d)); continue
                break
            if q is None:
                results.append({'sku': sku, 'status': 'skipped_no_time'}); continue
            if q.status_code != 402:
                e = {'sku': sku, 'qty': qty, 'status': q.status_code, 'body': q.text[:400]}; log(e); results.append(e); continue
            tq = time.time()
            qt = q.json()
            total = int(qt.get('total', 0))
            lp = p.get('list_price') or 0
            if total > max_total or (lp and total > lp * qty * 1.6 + 20000):
                e = {'sku': sku, 'qty': qty, 'total': total, 'status': 'rejected_price'}; log(e); results.append(e); continue
            if time.time() - tq > 60 or hard_end - time.time() < 35:
                e = {'sku': sku, 'status': 'not_paid_no_time', 'total': total}; log(e); results.append(e); continue
            pay = qt.get('pay', {})
            tx = kit.pay(pay['to'], int(pay['wei']), pay.get('data', '0x'), role='shop')
            body = None; st = None
            for _ in range(6):
                cf = c.post(base + '/api/supply', headers=H, json={'quote': qt.get('quote'), 'tx_hash': tx})
                st = cf.status_code
                try:
                    body = cf.json()
                except Exception:
                    body = {'raw': cf.text[:400]}
                if st < 300 or time.time() - tq > 110 or time.time() > hard_end - 3:
                    break
                if st in (400, 403, 404) and 'not' not in json.dumps(body).lower():
                    break
                time.sleep(3)
            e = {'sku': sku, 'name': p['name'], 'qty': qty, 'total': total, 'tx_hash': tx, 'status': st, 'response': body}
            log(e); results.append(e)
            if st is not None and st < 300:
                goods = qt.get('goods')
                try:
                    unit_cost = float(goods if goods else total) / qty
                except Exception:
                    unit_cost = total / qty
                floor = math.ceil(unit_cost * 1.01 + 211)
                sell = max(floor + 100, int(math.ceil(unit_cost * markup)) + 210)
                prices[sku] = {'price': sell, 'cost': round(unit_cost), 'name': p['name']}
                save('prices.json', prices)
        return {'window': w, 'results': results, 'prices': prices}
