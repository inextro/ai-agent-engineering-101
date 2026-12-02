import json, time, hashlib

def _brief(r):
    try:
        s = json.dumps(r, ensure_ascii=False)
    except Exception:
        s = str(r)
    return s[:300]

def _find_tx(r):
    if isinstance(r, dict):
        for k in ('tx', 'tx_hash', 'txhash', 'receipt'):
            if r.get(k):
                return str(r.get(k))
        for v in r.values():
            t = _find_tx(v)
            if t:
                return t
    return None

def plan_rows(plan):
    rows = []
    if isinstance(plan, dict):
        sub = plan.get('skus')
        if sub is None:
            sub = plan.get('rows')
        if sub is None:
            sub = plan
        plan = sub
    if isinstance(plan, dict):
        for k, v in plan.items():
            if isinstance(v, dict):
                rows.append(dict(v, sku=v.get('sku') or k))
    elif isinstance(plan, list):
        for v in plan:
            if isinstance(v, dict) and v.get('sku'):
                rows.append(v)
    out = []
    for r in rows:
        try:
            if int(r.get('buy') or 0) > 0:
                out.append(r)
        except Exception:
            continue
    out.sort(key=lambda r: -float(r.get('profit') or r.get('expected_profit') or 0))
    return out

def run(args, kit):
    now = int(args.get('now') or time.time())
    stubs = args.get('_tools') if kit.testing else None
    steps = []
    alarms = []
    bought = []
    sold = []
    halted = {'v': False}

    def call(name, a=None):
        if stubs is not None and name in stubs:
            return stubs[name](a or {}, kit)
        src = None
        for p in ('tools/%s/logic.py' % name, '../%s/logic.py' % name, '%s/logic.py' % name):
            try:
                src = open(p, encoding='utf8').read()
                break
            except Exception:
                continue
        if src is None:
            raise RuntimeError('logic.py not found: ' + name)
        ns = {'__name__': 'tool_' + name}
        exec(compile(src, name, 'exec'), ns)
        return ns['run'](a or {}, kit)

    def step(name, a=None, tool=None):
        try:
            r = call(tool or name, a)
            ok = True
            if isinstance(r, dict) and (r.get('ok') is False or r.get('error')):
                ok = False
                alarms.append(name + ': ' + _brief(r.get('error') or r))
            steps.append({'tool': name, 'ok': ok, 'summary': _brief(r)})
            return r
        except Exception as e:
            alarms.append(name + ' 오류: ' + str(e)[:200])
            steps.append({'tool': name, 'ok': False, 'summary': str(e)[:200]})
            return None

    def buy_step(name, a=None):
        try:
            r = call(name, a)
        except Exception as e:
            halted['v'] = True
            alarms.append('paid but not logged: %s tx unknown (%s)' % (name, str(e)[:150]))
            steps.append({'tool': name, 'ok': False, 'summary': str(e)[:200]})
            return None
        ok = True
        if isinstance(r, dict) and (r.get('ok') is False or r.get('error')):
            ok = False
            err = str(r.get('error') or r)
            tx = _find_tx(r)
            if tx or 'write:' in err or 'not in permission' in err:
                halted['v'] = True
                alarms.append('paid but not logged: %s %s' % (name, tx or 'tx unknown'))
            else:
                alarms.append(name + ': ' + _brief(r.get('error') or r))
        steps.append({'tool': name, 'ok': ok, 'summary': _brief(r)})
        return r

    def inner(r):
        if isinstance(r, dict) and isinstance(r.get('result'), dict):
            return r['result']
        return r if isinstance(r, dict) else {}

    def state_load():
        try:
            return json.load(open('shift_state.json', encoding='utf8'))
        except Exception:
            return {}

    def state_save(s):
        if kit.testing:
            return
        try:
            json.dump(s, open('shift_state.json', 'w', encoding='utf8'))
        except Exception:
            pass

    def still_open():
        try:
            w = inner(call('next_window'))
            return bool(w.get('open'))
        except Exception:
            return False

    def wait_retry():
        if not kit.testing:
            time.sleep(10.5)
        return still_open()

    def limited_food(rr):
        out = []
        for x in (rr.get('results') or []):
            if isinstance(x, dict) and x.get('reason') == 'rate_limited' and x.get('sku'):
                out.append(x['sku'])
        return out

    def limited_goods(gr):
        for x in (gr.get('refused') or []):
            if isinstance(x, dict) and x.get('reason') == 'rate_limited':
                return True
        return False

    nw = inner(step('next_window'))
    secs = nw.get('seconds_to_open')
    is_open = bool(nw.get('open'))
    if is_open or (secs is not None and secs <= 90):
        phase = 'window'
        if not is_open and not kit.testing and secs:
            time.sleep(min(int(secs), 90) + 1)
        step('ledger_sync')
        fc = inner(step('demand_forecast'))
        ff = inner(step('food_floor'))
        items = []
        seen = set()
        for src in (ff.get('restock_items'), fc.get('restock_items') or fc.get('items')):
            for it in (src or []):
                try:
                    sku = it.get('sku')
                    q = min(int(it.get('qty') or it.get('want') or 0), 6)
                    if sku and q > 0 and sku not in seen:
                        seen.add(sku)
                        items.append({'sku': sku, 'qty': q, 'price': it.get('price')})
                except Exception:
                    continue
        if items:
            rr = inner(buy_step('restock_v7', {'items': items, 'dry_run': False}))
            if not halted['v']:
                bought.append({'food': rr.get('bought') or rr.get('summary') or items})
            tries = 0
            while not halted['v'] and tries < 3:
                lim = limited_food(rr)
                if not lim:
                    break
                tries += 1
                if not wait_retry():
                    break
                rest = [i for i in items if i['sku'] in lim]
                steps.append({'tool': 'restock_v7', 'ok': True, 'summary': 'rate_limited 재호출 %d: %s' % (tries, ','.join(lim))})
                rr = inner(buy_step('restock_v7', {'items': rest, 'dry_run': False}))
                if not halted['v']:
                    bought.append({'food': rr.get('bought') or rr.get('summary') or rest})
        else:
            steps.append({'tool': 'restock_v7', 'ok': True, 'summary': '살 식품 없음'})
        if not halted['v']:
            step('goods_demand_build')
            step('stock_planner')
            rows = []
            try:
                if stubs is not None:
                    plan = stubs.get('_plan') or {}
                else:
                    plan = json.load(open('goods_plan.json', encoding='utf8'))
                rows = plan_rows(plan)
            except Exception as e:
                alarms.append('goods_plan 읽기 오류: ' + str(e)[:100])
            if not rows:
                steps.append({'tool': 'goods_buy', 'ok': True, 'summary': 'goods_buy: no rows'})
            for r in rows:
                if halted['v']:
                    break
                gr = inner(buy_step('goods_buy', {'sku': r['sku'], 'dry_run': False}))
                if gr.get('bought') or gr.get('paid') or gr.get('confirmed'):
                    bought.append({'goods': r['sku']})
                tries = 0
                while not halted['v'] and tries < 3 and limited_goods(gr):
                    tries += 1
                    if not wait_retry():
                        break
                    steps.append({'tool': 'goods_buy', 'ok': True, 'summary': 'rate_limited 재호출 %d: %s' % (tries, r['sku'])})
                    gr = inner(buy_step('goods_buy', {'sku': r['sku'], 'dry_run': False}))
                    if gr.get('bought') or gr.get('paid') or gr.get('confirmed'):
                        bought.append({'goods': r['sku']})
        nw2 = inner(step('next_window'))
        secs = nw2.get('seconds_to_open')
    else:
        phase = 'between'
        sc = inner(step('sales_check'))
        if sc.get('sold'):
            sold.append(sc.get('sold'))
        step('warranty_refund')
        step('price_engine')
        st = state_load()
        if now - int(st.get('forum', 0)) >= 300:
            fr = step('forum_promo')
            if fr is not None and not (isinstance(fr, dict) and fr.get('ok') is False):
                st['forum'] = now
        try:
            inv = call('inventory_counts')
            h = hashlib.md5(json.dumps(inv, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        except Exception as e:
            h = None
            alarms.append('inventory_counts 오류: ' + str(e)[:100])
        if h and h != st.get('card'):
            wr = step('write_card')
            if wr is not None:
                st['card'] = h
        state_save(st)
    if secs is None:
        sleep_s = 60
    else:
        sleep_s = max(30, min(300, int(secs) - 60))
    return {'phase': phase, 'steps': steps, 'alarms': alarms, 'bought': bought, 'sold': sold, 'sleep_s': sleep_s}
