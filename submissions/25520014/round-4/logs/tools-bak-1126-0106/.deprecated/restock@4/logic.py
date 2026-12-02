import httpx, json, time
from datetime import datetime, timezone, timedelta

ALLOWED = {'Gab7c8b3d','G02f9f99c','G159be1f8','G5c96ee78','G35745411','G00b8acf0','Gdd41552f','G1f5bc355','G36ca7485'}
DAY_LIMIT = 100000
WIN_LIMIT = 50000
STOCK_LIMIT = 250000
BAL_FLOOR = 4500000
MAX_QTY = 3
KST = timezone(timedelta(hours=9))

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
    e.setdefault('t', int(time.time()))
    l.append(e)
    save('restock_log.json', l[-300:])

def kst_day(ts):
    try:
        return datetime.fromtimestamp(float(ts), KST).strftime('%Y-%m-%d')
    except Exception:
        return ''

def paid_entries():
    l = load('restock_log.json', [])
    out = []
    if isinstance(l, list):
        for e in l:
            if isinstance(e, dict) and (e.get('tx_hash') or e.get('tx') or e.get('paid')):
                try:
                    out.append((float(e.get('t', 0)), int(e.get('total') or e.get('paid_total') or 0), e.get('window_closes')))
                except Exception:
                    pass
    return out

def spent_today(now):
    d = kst_day(now)
    return sum(t for ts, t, w in paid_entries() if kst_day(ts) == d)

def spent_window(closes):
    return sum(t for ts, t, w in paid_entries() if w is not None and closes is not None and abs(float(w) - float(closes)) < 1)

def validate(args):
    sku = str(args.get('sku', '')).strip()
    if args.get('keyword') or args.get('items'):
        return None, 'keyword_or_items_not_allowed_use_exact_sku'
    if sku not in ALLOWED:
        return None, 'sku_not_allowed'
    try:
        qty = int(args.get('qty', 0))
    except Exception:
        return None, 'bad_qty'
    if qty < 1 or qty > MAX_QTY:
        return None, 'qty_must_be_1_to_3'
    try:
        med = float(args.get('median_6h'))
        n6 = int(args.get('settles_6h'))
    except Exception:
        return None, 'median_6h_and_settles_6h_required'
    if n6 < 3:
        return None, 'settles_6h_below_3'
    if med <= 0:
        return None, 'bad_median'
    return {'sku': sku, 'qty': qty, 'median': med, 'n6': n6}, None

def balance(kit, c, credit_wei):
    addr = kit.address('shop')
    r = c.post('https://rpc-testnet.maroo.io', json={'jsonrpc': '2.0', 'id': 1, 'method': 'eth_getBalance', 'params': [addr, 'latest']})
    return int(r.json()['result'], 16) // int(credit_wei)

def run(args, kit):
    t0 = time.time()
    hard_end = t0 + 168
    p, err = validate(args)
    if err:
        return {'status': 'rejected', 'reason': err}
    sku, qty, med = p['sku'], p['qty'], p['median']
    if kit.testing:
        return {'status': 'dry_run', 'plan': p, 'spent_today': spent_today(time.time())}
    base = kit.market.rstrip('/')
    H = {'authorization': 'Bearer ' + kit.token('shop'), 'content-type': 'application/json'}
    with httpx.Client(timeout=20) as c:
        try:
            ch = c.get(base + '/api/chain').json()
            credit_wei = int(ch.get('credit_wei', 10**15))
            bal = balance(kit, c, credit_wei)
        except Exception as ex:
            return {'status': 'rejected', 'reason': 'balance_unreadable', 'detail': str(ex)[:200], 'alert': 'tool_error'}
        if bal < BAL_FLOOR:
            return {'status': 'rejected', 'reason': 'balance_below_floor', 'balance': bal, 'alert': 'balance_floor'}
        day_spent = spent_today(time.time())
        if day_spent >= DAY_LIMIT:
            return {'status': 'rejected', 'reason': 'daily_limit_reached', 'spent_today': day_spent, 'alert': 'daily_limit'}
        try:
            inv = c.get(base + '/api/inventory', headers=H).json()
        except Exception as ex:
            return {'status': 'rejected', 'reason': 'inventory_unreadable', 'detail': str(ex)[:200], 'alert': 'tool_error'}
        units = inv.get('units', []) if isinstance(inv, dict) else (inv if isinstance(inv, list) else [])
        have = sum(1 for u in units if isinstance(u, dict) and u.get('sku') == sku)
        stock_cost = 0
        for u in units:
            try:
                stock_cost += int(u.get('cost') or 0)
            except Exception:
                pass
        if have >= 2:
            return {'status': 'rejected', 'reason': 'already_have_2_or_more', 'have': have}
        if args.get('dry_run'):
            return {'status': 'dry_run', 'plan': p, 'have': have, 'balance': bal, 'spent_today': day_spent, 'stock_cost': stock_cost}
        w = c.get(base + '/api/restock').json()
        off = float(w.get('now', time.time())) - time.time()
        snow = lambda: time.time() + off
        if not w.get('open'):
            wait = float(w.get('opens_at', 0) or 0) - snow()
            if 0 < wait <= 90:
                time.sleep(wait + 1)
                w = c.get(base + '/api/restock').json()
                off = float(w.get('now', time.time())) - time.time()
            if not w.get('open'):
                return {'status': 'closed', 'window': w}
        closes = float(w.get('closes_at', snow() + 180))
        win_spent = spent_window(closes)
        q = None
        while True:
            if snow() > closes - 2 or time.time() > hard_end - 50:
                q = None; break
            q = c.post(base + '/api/supply', headers=H, json={'sku': sku, 'qty': qty})
            if q.status_code == 429:
                try:
                    d = float(q.json().get('wait', 10))
                except Exception:
                    d = 10
                if time.time() + d > hard_end - 50 or snow() + d > closes - 2:
                    q = None; break
                time.sleep(max(0.5, d)); continue
            break
        if q is None:
            return {'status': 'skipped_no_time'}
        if q.status_code != 402:
            e = {'sku': sku, 'qty': qty, 'status': q.status_code, 'body': q.text[:400]}; log(e); return e
        tq = time.time()
        qt = q.json()
        total = int(qt.get('total', 0))
        unit = total / qty if qty else total
        reasons = []
        if total <= 0:
            reasons.append('bad_total')
        if day_spent + total > DAY_LIMIT:
            reasons.append('would_exceed_daily_100k')
        if win_spent + total > WIN_LIMIT:
            reasons.append('would_exceed_window_50k')
        if stock_cost + total > STOCK_LIMIT:
            reasons.append('would_exceed_stock_250k')
        if bal - total < BAL_FLOOR:
            reasons.append('would_drop_below_balance_floor')
        margin = med * 0.99 - 210 - unit
        if margin < unit * 0.10:
            reasons.append('margin_below_10pct')
        if reasons:
            e = {'sku': sku, 'qty': qty, 'total': total, 'unit': round(unit), 'median': med, 'status': 'not_paid', 'reasons': reasons}
            log(e)
            if 'would_exceed_daily_100k' in reasons:
                e['alert'] = 'daily_limit'
            if 'would_drop_below_balance_floor' in reasons:
                e['alert'] = 'balance_floor'
            return e
        if time.time() - tq > 60 or hard_end - time.time() < 40:
            e = {'sku': sku, 'status': 'not_paid_no_time', 'total': total}; log(e); return e
        pay = qt.get('pay', {})
        tx = kit.pay(pay['to'], int(pay['wei']), pay.get('data', '0x'), role='shop')
        body = None; st = None
        for _ in range(8):
            cf = c.post(base + '/api/supply', headers=H, json={'quote': qt.get('quote'), 'tx_hash': tx})
            st = cf.status_code
            try:
                body = cf.json()
            except Exception:
                body = {'raw': cf.text[:400]}
            if st < 300 or time.time() - tq > 110 or time.time() > hard_end - 3:
                break
            time.sleep(4)
        ok = st is not None and st < 300
        e = {'sku': sku, 'qty': qty, 'total': total, 'unit': round(unit), 'median': med, 'tx_hash': tx, 'confirm_status': st, 'confirmed': ok, 'window_closes': closes, 'body': body if ok else str(body)[:400]}
        log(e)
        if ok:
            prices = load('prices.json', {})
            if not isinstance(prices, dict):
                prices = {}
            if sku not in prices:
                prices[sku] = int(max(med * 0.95, unit * 1.01 + 210))
                save('prices.json', prices)
        else:
            e['alert'] = 'tool_error'
        e['spent_today_after'] = day_spent + total
        if day_spent + total >= DAY_LIMIT:
            e['alert'] = 'daily_limit'
        return e
