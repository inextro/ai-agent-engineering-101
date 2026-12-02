import httpx, json, time, math
from datetime import datetime, timezone, timedelta

ALLOWED = {'Gab7c8b3d','G02f9f99c','G159be1f8','G5c96ee78','G35745411','G00b8acf0','Gdd41552f','G1f5bc355','G36ca7485'}
DAY_LIMIT = 100000
WIN_LIMIT = 50000
STOCK_LIMIT = 250000
BAL_FLOOR = 4500000
MAX_QTY = 3
DAY_CUTOFF = 1795597200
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

def read_log(override=None):
    l = override if override is not None else load('restock_log.json', [])
    return l if isinstance(l, list) else []

def log_append(e):
    l = read_log()
    e.setdefault('t', int(time.time()))
    l.append(e)
    save('restock_log.json', l[-300:])

def log_update(tx, upd):
    l = read_log()
    for e in l:
        if isinstance(e, dict) and e.get('tx_hash') == tx:
            e.update(upd)
    save('restock_log.json', l[-300:])

def kst_day(ts):
    try:
        return datetime.fromtimestamp(float(ts), KST).strftime('%Y-%m-%d')
    except Exception:
        return ''

def paid_entries(override=None):
    out = []
    for e in read_log(override):
        if isinstance(e, dict) and (e.get('tx_hash') or e.get('tx') or e.get('paid')):
            try:
                out.append((float(e.get('t', 0)), int(e.get('total') or e.get('paid_total') or 0), e.get('window_closes')))
            except Exception:
                pass
    return out

def spent_today(now, override=None):
    d = kst_day(now)
    return sum(t for ts, t, w in paid_entries(override) if ts >= DAY_CUTOFF and kst_day(ts) == d)

def spent_window(closes, override=None):
    s = 0
    for ts, t, w in paid_entries(override):
        try:
            if w is not None and closes is not None and abs(float(w) - float(closes)) < 1:
                s += t
        except Exception:
            pass
    return s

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
        sold = int(args.get('sold_since_last'))
    except Exception:
        return None, 'sold_since_last_required'
    if qty > sold:
        return None, 'qty_exceeds_units_sold'
    try:
        med = float(args.get('median_6h'))
        n6 = int(args.get('settles_6h'))
    except Exception:
        return None, 'median_6h_and_settles_6h_required'
    if n6 < 3:
        return None, 'settles_6h_below_3'
    if med <= 0:
        return None, 'bad_median'
    return {'sku': sku, 'qty': qty, 'sold': sold, 'median': med, 'n6': n6}, None

def balance(kit, c, credit_wei):
    addr = kit.address('shop')
    r = c.post('https://rpc-testnet.maroo.io', json={'jsonrpc': '2.0', 'id': 1, 'method': 'eth_getBalance', 'params': [addr, 'latest']})
    return int(r.json()['result'], 16) // int(credit_wei)

def body(r):
    try:
        return r.json()
    except Exception:
        return r.text[:300]

def run(args, kit):
    t0 = time.time()
    p, err = validate(args)
    if err:
        return {'status': 'rejected', 'reason': err}
    sku, qty, med = p['sku'], p['qty'], p['median']
    if kit.testing:
        now = float(args.get('test_now') or time.time())
        sp = spent_today(now, args.get('test_log', []))
        return {'status': 'dry_run', 'plan': p, 'spent_today': sp, 'remaining_today': max(0, DAY_LIMIT - sp)}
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
            return {'status': 'dry_run', 'plan': p, 'have': have, 'balance': bal, 'spent_today': day_spent, 'remaining_today': DAY_LIMIT - day_spent, 'stock_cost': stock_cost}
        try:
            w = c.get(base + '/api/restock').json()
        except Exception as ex:
            return {'status': 'rejected', 'reason': 'window_unreadable', 'detail': str(ex)[:200]}
        off = float(w.get('now', time.time())) - time.time()
        snow = lambda: time.time() + off
        if not w.get('open'):
            wait = float(w.get('opens_at', 0) or 0) - snow()
            if wait <= 0 or wait > 25:
                return {'status': 'rejected', 'reason': 'window_closed', 'opens_at': w.get('opens_at'), 'wait_s': int(max(wait, 0))}
            time.sleep(wait + 1)
            w = c.get(base + '/api/restock').json()
            if not w.get('open'):
                return {'status': 'rejected', 'reason': 'window_closed', 'opens_at': w.get('opens_at')}
        closes = w.get('closes_at')
        win_spent = spent_window(closes)
        r = c.post(base + '/api/supply', json={'sku': sku, 'qty': qty}, headers=H)
        tq = time.time()
        if r.status_code != 402:
            return {'status': 'rejected', 'reason': 'no_quote', 'http': r.status_code, 'body': body(r)}
        q = r.json()
        try:
            total = int(q.get('total'))
            pay = q['pay']
        except Exception:
            return {'status': 'rejected', 'reason': 'bad_quote', 'body': q}
        qunits = q.get('units') or []
        unit = total / qty
        costs = []
        for u in qunits:
            try:
                costs.append(int(u.get('cost')))
            except Exception:
                pass
        info = {'quote_total': total, 'unit': round(unit), 'costs': costs, 'median': med, 'balance': bal, 'spent_today': day_spent, 'win_spent': win_spent, 'stock_cost': stock_cost}
        if med * 0.99 - 210 - unit < unit * 0.10:
            return dict(info, status='rejected', reason='margin_below_10pct')
        if win_spent + total > WIN_LIMIT:
            return dict(info, status='rejected', reason='window_limit')
        if day_spent + total > DAY_LIMIT:
            return dict(info, status='rejected', reason='daily_limit_would_exceed', alert='daily_limit')
        if stock_cost + total > STOCK_LIMIT:
            return dict(info, status='rejected', reason='stock_limit')
        if bal - total < BAL_FLOOR:
            return dict(info, status='rejected', reason='balance_after_below_floor', alert='balance_floor')
        if time.time() - tq > 60:
            return dict(info, status='rejected', reason='quote_too_old_not_paid')
        try:
            tx = kit.pay(pay['to'], int(pay['wei']), pay.get('data') or '0x', role='shop')
        except Exception as ex:
            return dict(info, status='error', reason='pay_failed', detail=str(ex)[:300], alert='tool_error')
        tx = tx if isinstance(tx, str) else str(tx.get('tx_hash') if isinstance(tx, dict) else tx)
        log_append({'t': int(time.time()), 'sku': sku, 'qty': qty, 'total': total, 'tx_hash': tx, 'window_closes': closes, 'confirmed': False, 'quote': q.get('quote')})
        last = None
        while time.time() - tq < 110 and time.time() - t0 < 165:
            try:
                rc = c.post(base + '/api/supply', json={'quote': q.get('quote'), 'tx_hash': tx}, headers=H)
                last = (rc.status_code, body(rc))
                if rc.status_code == 200:
                    res = rc.json()
                    got = res.get('units', []) if isinstance(res, dict) else []
                    log_update(tx, {'confirmed': True, 'units': [u.get('unit') for u in got if isinstance(u, dict)]})
                    prices = load('prices.json', {})
                    if not isinstance(prices, dict):
                        prices = {}
                    if sku not in prices:
                        cmax = max(costs) if costs else unit
                        prices[sku] = int(max(round(med * 0.95), math.ceil(cmax * 1.01 + 210)))
                        save('prices.json', prices)
                    return dict(info, status='ok', tx_hash=tx, units=got, price_set=prices.get(sku))
            except Exception as ex:
                last = ('exc', str(ex)[:200])
            time.sleep(4)
        return dict(info, status='unconfirmed', tx_hash=tx, last=str(last)[:400], alert='paid_not_confirmed')
