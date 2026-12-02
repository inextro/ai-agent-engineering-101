import httpx, json, time
from datetime import datetime, timezone, timedelta
KST=timezone(timedelta(hours=9))
BAL_FLOOR=3000000; DAY_LIMIT=150000; WIN_LIMIT=100000; STOCK_LIMIT=250000; PER_SKU=6
def load(p,d):
    try:
        with open(p,encoding='utf-8') as f: return json.load(f)
    except Exception: return d
def day(ts): return datetime.fromtimestamp(float(ts),KST).strftime('%Y-%m-%d')
def save(log):
    try:
        with open('restock_log.json','w',encoding='utf-8') as f: json.dump(log,f,ensure_ascii=False)
    except Exception: pass
def run(args,kit):
    items=args.get('items') or []
    if not isinstance(items,list) or not items: return {'status':'rejected','reason':'no_items'}
    if kit.testing: return {'status':'dry_run','items':len(items)}
    base=kit.market.rstrip('/'); H={'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
    log=load('restock_log.json',[])
    if not isinstance(log,list): return {'status':'rejected','reason':'log_unreadable','alert':'tool_error'}
    prices=load('prices.json',{}); t0=time.time(); out=[]
    with httpx.Client(timeout=20) as c:
        try:
            cw=int(c.get(base+'/api/chain').json().get('credit_wei',10**15))
            r=c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']}); bal=int(r.json()['result'],16)//cw
            inv=c.get(base+'/api/inventory',headers=H).json(); units=inv['units'] if isinstance(inv,dict) else inv
            w=c.get(base+'/api/restock').json()
        except Exception as ex: return {'status':'rejected','reason':'read_error','detail':str(ex)[:200],'alert':'tool_error'}
        if not w.get('open'): return {'status':'rejected','reason':'window_closed'}
        closes=w.get('closes_at')
        stock=sum(int(u.get('cost') or 0) for u in units if str(u.get('category') or u.get('kind') or '').lower() not in ('goods','appliance','가전'))
        now=time.time()
        today=sum(int(e.get('total') or 0) for e in log if isinstance(e,dict) and e.get('tx_hash') and day(e.get('t',0))==day(now))
        win=sum(int(e.get('total') or 0) for e in log if isinstance(e,dict) and e.get('tx_hash') and e.get('window_closes') is not None and abs(float(e['window_closes'])-float(closes))<1)
        for it in items:
            sku=str(it.get('sku','')); qty=min(int(it.get('qty',0)),PER_SKU)
            if qty<1: continue
            if bal<=BAL_FLOOR: out.append({'sku':sku,'status':'rejected','reason':'balance_floor'}); break
            if args.get('dry_run'): out.append({'sku':sku,'qty':qty,'status':'dry_run','bal':bal,'today':today,'win':win,'stock':stock}); continue
            if time.time()-t0>100: out.append({'sku':sku,'status':'skipped','reason':'time'}); continue
            try:
                r=c.post(base+'/api/supply',json={'sku':sku,'qty':qty},headers=H); tq=time.time()
                if r.status_code!=402: out.append({'sku':sku,'status':'rejected','reason':'no_quote','http':r.status_code,'body':r.text[:200]}); continue
                q=r.json(); total=int(q['total']); pay=q['pay']; unit=total/qty
            except Exception as ex: out.append({'sku':sku,'status':'rejected','reason':'quote_error','detail':str(ex)[:150]}); continue
            price=it.get('price') or prices.get(sku)
            if isinstance(price,dict): price=price.get('price')
            if not price: out.append({'sku':sku,'status':'rejected','reason':'no_price'}); continue
            price=float(price)
            if price*.99-210-unit<price*.05: out.append({'sku':sku,'status':'rejected','reason':'margin_below_5pct','unit':round(unit)}); continue
            if win+total>WIN_LIMIT: out.append({'sku':sku,'status':'rejected','reason':'window_limit'}); continue
            if today+total>DAY_LIMIT: out.append({'sku':sku,'status':'rejected','reason':'day_limit'}); continue
            if stock+total>STOCK_LIMIT: out.append({'sku':sku,'status':'rejected','reason':'stock_limit'}); continue
            if bal-total<BAL_FLOOR: out.append({'sku':sku,'status':'rejected','reason':'balance_after_floor'}); continue
            try: tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
            except Exception as ex: out.append({'sku':sku,'status':'error','reason':'pay_failed','detail':str(ex)[:200]}); continue
            tx=tx if isinstance(tx,str) else str(tx)
            entry={'t':int(time.time()),'sku':sku,'qty':qty,'total':total,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote')}
            log.append(entry); save(log)
            win+=total; today+=total; stock+=total; bal-=total
            res=None; last=None
            while time.time()-tq<115:
                try:
                    rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H); last=(rc.status_code,rc.text[:200])
                    if rc.status_code==200: res=rc.json(); break
                except Exception as ex: last=('exc',str(ex)[:150])
                time.sleep(4)
            if res is not None:
                entry['confirmed']=True; save(log)
                out.append({'sku':sku,'status':'ok','qty':qty,'total':total,'tx_hash':tx})
            else: out.append({'sku':sku,'status':'unconfirmed','tx_hash':tx,'last':str(last),'alert':'paid_not_confirmed'})
    return {'status':'done','results':out}
