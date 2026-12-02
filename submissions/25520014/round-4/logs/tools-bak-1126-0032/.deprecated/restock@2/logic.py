import httpx, json, time, os

def _load_prices():
    try:
        with open('price_list.json', 'r', encoding='utf-8') as f:
            x=json.load(f)
        return x.get('prices', x) if isinstance(x,dict) else {}
    except Exception:
        return {}

def _log(entry):
    try:
        try:
            with open('restock_log.json','r',encoding='utf-8') as f: old=json.load(f)
            if not isinstance(old,list): old=[]
        except Exception: old=[]
        old.append(entry)
        with open('restock_log.json','w',encoding='utf-8') as f: json.dump(old,f,ensure_ascii=False)
    except Exception: pass

def run(args, kit):
    base=kit.market.rstrip('/')
    items=args.get('items',[])
    if not items: return {'error':'items required'}
    prices=_load_prices()
    headers={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
    with httpx.Client(timeout=30) as c:
        w=c.get(base+'/api/restock',headers=headers)
        if w.status_code!=200: return {'error':'restock_check_failed','status':w.status_code,'body':w.text}
        try: window=w.json()
        except Exception: window={'raw':w.text}
        if isinstance(window,dict) and (window.get('open') is False or window.get('status') in ('closed','waiting')):
            return {'status':'closed','window':window}
        results=[]; last_quote=0
        for it in items:
            sku=it['sku']; qty=int(it['qty'])
            if qty<=0: results.append({'sku':sku,'status':'invalid_qty'}); continue
            listed=prices.get(sku)
            if isinstance(listed,dict): listed=listed.get('price',listed.get('sell_price',listed.get('unit_price')))
            if listed is not None: listed=int(listed)
            while True:
                wait=max(0,10-(time.time()-last_quote))
                if wait: time.sleep(wait)
                q=c.post(base+'/api/supply',headers=headers,json={'sku':sku,'qty':qty})
                if q.status_code==429:
                    try: delay=float(q.json().get('wait',10))
                    except Exception: delay=10
                    time.sleep(max(0,delay)); continue
                last_quote=time.time(); break
            if q.status_code!=402:
                e={'sku':sku,'qty':qty,'status':q.status_code,'body':q.text}; _log(e); results.append(e); continue
            quote=q.json(); total=int(quote.get('total',0))
            expected=(listed*qty) if listed is not None else None
            if total>150000 or (expected is not None and total>expected):
                e={'sku':sku,'qty':qty,'quote':quote.get('quote'),'total':total,'status':'rejected_price_limit'}; _log(e); results.append(e); continue
            pay=quote.get('pay',{}); tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data','0x'),role='shop')
            confirm=c.post(base+'/api/supply',headers=headers,json={'quote':quote.get('quote'),'tx_hash':tx})
            try: body=confirm.json()
            except Exception: body={'raw':confirm.text}
            e={'sku':sku,'qty':qty,'quote':quote.get('quote'),'total':total,'tx_hash':tx,'status':confirm.status_code,'response':body}; _log(e); results.append(e)
        return {'window':window,'results':results}