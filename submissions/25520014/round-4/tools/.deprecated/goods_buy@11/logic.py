import httpx, json, time, os
from datetime import datetime, timezone, timedelta
KST=timezone(timedelta(hours=9))
BAL_FLOOR=3000000; COST_LIMIT=1500000; MAX_UNITS=8; LOSS=200000
def load(p,d):
    try:
        with open(p,encoding='utf-8') as f: return json.load(f)
    except Exception: return d
def save(p,o):
    try:
        with open(p,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False)
    except Exception: pass
def oplog(t):
    try:
        os.makedirs('logs',exist_ok=True)
        with open('logs/ops.log','a',encoding='utf-8') as f: f.write(datetime.now(KST).strftime('%Y-%m-%d %H:%M KST')+' [가전] '+t+'\n')
    except Exception: pass
def run(args,kit):
    T=kit.testing
    plan=args.get('test_plan') if T else load('goods_plan.json',None)
    if not plan or not isinstance(plan.get('skus'),dict): return {'ok':False,'reason':'no_plan','payment_attempted':False}
    if not T:
        try: age=time.time()-os.path.getmtime('goods_plan.json')
        except Exception: age=1e9
        if age>1800: return {'ok':False,'reason':'plan_stale_run_stock_planner','payment_attempted':False}
    over=args.get('test_over') if T else load('goods_overrides.json',{})
    over=over if isinstance(over,dict) else {}
    base=kit.market.rstrip('/'); H={} if T else {'authorization':'Bearer '+kit.token('shop'),'content-type':'application/json'}
    c=None if T else httpx.Client(timeout=20)
    try:
        if T:
            bal=int(args.get('test_bal',5000000)); units=args.get('test_units',[]); closes=1; opened=True
        else:
            cw=int(c.get(base+'/api/chain').json().get('credit_wei',10**15))
            r=c.post('https://rpc-testnet.maroo.io',json={'jsonrpc':'2.0','id':1,'method':'eth_getBalance','params':[kit.address('shop'),'latest']}); bal=int(r.json()['result'],16)//cw
            inv=c.get(base+'/api/inventory',headers=H).json(); units=inv['units'] if isinstance(inv,dict) else inv
            w=c.get(base+'/api/restock').json(); opened=bool(w.get('open')); closes=w.get('closes_at')
    except Exception as ex: return {'ok':False,'reason':'read_error','detail':str(ex)[:200],'payment_attempted':False}
    if not opened: return {'ok':False,'reason':'window_closed','payment_attempted':False}
    gu=[u for u in units if u.get('kind')!='food']
    gcost=sum(int(u.get('cost') or 0) for u in gu)
    eq=bal+sum(int(u.get('cost') or 0) for u in units)
    today=datetime.now(KST).strftime('%Y-%m-%d')
    e=load('goods_equity.json',{}) if not T else {}
    if e.get('day')!=today: e={'day':today,'high':eq}
    e['high']=max(e['high'],eq)
    if not T: save('goods_equity.json',e)
    if e['high']-eq>=LOSS: return {'ok':False,'reason':'day_loss_goods_stop','equity':eq,'high':e['high'],'alert':'day_loss','payment_attempted':False}
    log=load('goods_log.json',[]) if not T else []
    if any(x.get('window_closes') is not None and closes is not None and abs(float(x['window_closes'])-float(closes))<1 for x in log if x.get('tx_hash')): return {'ok':False,'reason':'one_per_window','payment_attempted':False}
    if len(gu)>=MAX_UNITS: return {'ok':False,'reason':'max_units','payment_attempted':False}
    skus=plan['skus']; want=args.get('sku')
    if want and want not in skus: return {'ok':False,'reason':'sku_not_in_plan','payment_attempted':False}
    cands=[(float(v.get('profit') or 0),k) for k,v in skus.items() if isinstance(v,dict) and int(v.get('buy') or 0)>0 and (not want or k==want)]
    if want and not cands: return {'ok':False,'reason':'buy_is_0','payment_attempted':False}
    cands.sort(reverse=True); refused=[]
    for pr,sku in cands:
        v=skus[sku]; mx=(over.get(sku) or {}).get('max')
        held=sum(1 for u in gu if u.get('sku')==sku)
        if mx is not None and held>=int(mx): refused.append({'sku':sku,'reason':'override_max'}); continue
        if args.get('dry_run'): return {'ok':True,'dry_run':True,'sku':sku,'profit':pr,'bal':bal,'goods_cost':gcost,'units':len(gu),'payment_attempted':False}
        try:
            if T:
                q=args.get('test_quote',{'total':400000,'pay':{'to':'0x'+'0'*40,'wei':1,'data':'0x'},'quote':'q'}); tq=time.time()
            else:
                r=c.post(base+'/api/supply',json={'sku':sku,'qty':1},headers=H); tq=time.time()
                if r.status_code!=402: refused.append({'sku':sku,'reason':'no_quote','http':r.status_code,'body':r.text[:150]}); continue
                q=r.json()
            total=int(q['total']); pay=q['pay']
        except Exception as ex: refused.append({'sku':sku,'reason':'quote_error','detail':str(ex)[:120]}); continue
        price=float(v.get('price') or 0)
        if bal-total<BAL_FLOOR: refused.append({'sku':sku,'reason':'balance_floor','total':total}); continue
        if gcost+total>COST_LIMIT: refused.append({'sku':sku,'reason':'goods_cost_limit','total':total}); continue
        if price*.99-210-total<=0: refused.append({'sku':sku,'reason':'no_profit_at_quote','total':total}); continue
        try: tx=kit.pay(pay['to'],int(pay['wei']),pay.get('data') or '0x',role='shop')
        except Exception as ex: refused.append({'sku':sku,'reason':'pay_failed','detail':str(ex)[:150]}); continue
        tx=tx if isinstance(tx,str) else str(tx)
        ent={'t':int(time.time()),'sku':sku,'total':total,'tx_hash':tx,'window_closes':closes,'confirmed':False,'quote':q.get('quote')}
        log.append(ent)
        if T: return {'ok':True,'status':'ok','sku':sku,'total':total,'tx_hash':tx,'payment_attempted':True}
        save('goods_log.json',log)
        res=None; last=None
        while time.time()-tq<110:
            try:
                rc=c.post(base+'/api/supply',json={'quote':q.get('quote'),'tx_hash':tx},headers=H); last=(rc.status_code,rc.text[:150])
                if rc.status_code==200: res=rc.json(); break
            except Exception as ex: last=('exc',str(ex)[:120])
            time.sleep(4)
        if res is not None:
            ent['confirmed']=True; save('goods_log.json',log)
            oplog('구매 %s 원가 %d 확정 tx %s'%(sku,total,tx))
            return {'ok':True,'status':'ok','sku':sku,'total':total,'tx_hash':tx,'payment_attempted':True}
        oplog('구매 %s 원가 %d 송금했으나 미확정 tx %s'%(sku,total,tx))
        return {'ok':False,'status':'unconfirmed','sku':sku,'tx_hash':tx,'last':str(last),'alert':'paid_not_confirmed','payment_attempted':True}
    return {'ok':False,'reason':'nothing_bought','refused':refused,'payment_attempted':False}
