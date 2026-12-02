def run(args, kit):
    alerts = []
    out = {}
    steps = [('demand_collect','demand_collect'), ('sales_check','sales_check'), ('price_engine','price_engine'), ('forum_promo','forum_promo'), ('next_window','next_window')]
    for label, tool in steps:
        try:
            out[label] = kit.call(tool, {})
        except Exception as e:
            alerts.append(label + ': ' + str(e)[:200])
            out[label] = None
    w = out.get('next_window') or {}
    f = out.get('forum_promo') or {}
    s = out.get('sales_check') or {}
    return {
        'alerts': alerts,
        'sales': s.get('complete', s.get('sales')),
        'forum': {'posted': f.get('posted'), 'wait': f.get('wait')},
        'window': {
            'open': w.get('open'),
            'opens_at': w.get('opens_at'),
            'opens_at_kst': w.get('opens_at_kst'),
            'opens_in': w.get('seconds_to_open')
        },
        'max_sleep': w.get('max_sleep', 0)
    }
