import httpx, json, time

def run(args, kit):
    base = kit.market.rstrip('/')
    items = args.get('items', [])
    if not items:
        return {"error":"items required"}
    headers = {"authorization": "Bearer " + kit.token('shop'), "content-type":"application/json"}
    with httpx.Client(timeout=30) as c:
        r = c.get(base + '/api/restock', headers=headers)
        if r.status_code != 200:
            return {"error":"restock_check_failed", "status":r.status_code, "body":r.text}
        try: window = r.json()
        except Exception: window = {"raw":r.text}
        if isinstance(window, dict) and (window.get('open') is False or window.get('status') in ('closed','waiting')):
            return {"status":"closed", "window":window}
        results=[]
        for it in items:
            sku, qty = it['sku'], int(it['qty'])
            q = c.post(base+'/api/supply', headers=headers, json={"sku":sku,"qty":qty})
            if q.status_code != 402:
                results.append({"sku":sku,"qty":qty,"status":q.status_code,"body":q.text})
                continue
            quote = q.json()
            pay = quote.get('pay', {})
            tx = kit.pay(pay['to'], int(pay['wei']), pay.get('data','0x'), role='shop')
            confirm = c.post(base+'/api/supply', headers=headers, json={"quote":quote,"tx_hash":tx})
            try: body=confirm.json()
            except Exception: body={"raw":confirm.text}
            results.append({"sku":sku,"qty":qty,"status":confirm.status_code,"response":body,"tx_hash":tx})
        return {"window":window,"results":results}