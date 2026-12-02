import httpx, json, time, statistics
CACHE='sealed_sales.jsonl'
def norm(s):
    s=str(s or '').strip().lower().rstrip('/')
    for suf in ('/.well-known/agent-card.json','/.well-known/agent.json'):
        if s.endswith(suf): s=s[:-len(suf)]
    return s.rstrip('/')
def walk(d,keys):
    if isinstance(d,dict):
        for k in keys:
            if d.get(k) is not None and not isinstance(d.get(k),(dict,list)): return d[k]
        for v in d.values():
            r=walk(v,keys)
            if r is not None: return r
    return None
def num(x,default=0.0):
    try: return float(x)
    except Exception: return default
def hours_left(u,now):
    for k in ('hours_left','shelf_hours_left','hours_to_expiry'):
        if u.get(k) is not None: return num(u.get(k))
    for k in ('expires_ts','expires_at','expiry_ts','expires'):
        v=u.get(k)
        if isinstance(v,(int,float)): return (v-now)/3600.0
    return None
def compute(sales,units,kinds,shelf=None,supply=None,now=None):
    shelf=shelf or {}; supply=supply or {}; now=now or time.time()
    inv_cost={}
    for u in units:
        c=u.get('cost')
        if c is not None and num(c)>0: inv_cost.setdefault(u.get('sku'),[]).append(num(c))
    def unit_cost(sku):
        l=supply.get(sku)
        if l: return statistics.median(l)
        l=inv_cost.get(sku)
        if l: return statistics.median(l)
        return None
    agg={}
    for s in sales:
        sku=s['sku']
        if kinds.get(sku)!='food': continue
        a=agg.setdefault(sku,{'n':0,'profit':0.0,'last':0,'nocost':False})
        cost=s.get('cost')
        if cost is None: cost=unit_cost(sku)
        if cost is None:
            a['nocost']=True; cost=0.0
        a['n']+=1; a['profit']+=s['amount']-s.get('fee',0)-cost; a['last']=s['amount']
    table=[]; items=[]
    for sku,a in agg.items():
        if a['n']<2: continue
        cost=unit_cost(sku)
        if cost is None:
            table.append({'sku':sku,'sold_24h':a['n'],'result':'skipped_no_cost'}); continue
        if a['profit']<=0 or a['nocost']: continue
        on=0
        for u in units:
            if u.get('sku')!=sku: continue
            h=hours_left(u,now)
            if h is None or h>12: on+=1
        want=max(0,3-on)
        row={'sku':sku,'sold_24h':a['n'],'on_hand':on,'want':want,'profit':int(a['profit'])}
        if want>0:
            row['result']='ask_restock_v7'
            items.append({'sku':sku,'q':want,'cost':int(round(cost)),'price':a['last'],'shelf_hours':shelf.get(sku)})
        else: row['result']='enough'
        table.append(row)
    return table,items
def run(args,kit):
    if 'test_sales' in args:
        t,i=compute(args['test_sales'],args.get('test_units',[]),args.get('test_kinds',{}),None,args.get('test_supply',{}),args.get('test_now'))
        return {'table':t,'restock_items':i}
    h={'authorization':'Bearer '+kit.token('shop')}
    now=time.time(); since=now-86400; since72=now-72*3600
    mes={norm(kit.shop_url)}
    cache={}
    try:
        for l in open(CACHE,encoding='utf-8'):
            try:
                o=json.loads(l); cache[o['seq']]=o
            except Exception: pass
    except Exception: pass
    supply={}
    with httpx.Client(timeout=40) as c:
        inv=c.get(kit.market+'/api/inventory',headers=h).json()
        units=inv['units'] if isinstance(inv,dict) else inv
        cat=c.get(kit.market+'/api/catalog',headers=h).json()
        lst=cat
        if isinstance(cat,dict): lst=cat.get('items') or cat.get('skus') or cat.get('catalog') or []
        if isinstance(lst,dict): lst=[dict(v,sku=k) for k,v in lst.items() if isinstance(v,dict)]
        kinds={e['sku']:e.get('kind') for e in lst if isinstance(e,dict) and e.get('sku')}
        shelf={e['sku']:e.get('shelf_hours') for e in lst if isinstance(e,dict) and e.get('sku')}
        sales=[]; after=int(args.get('after',9000)); seen=set()
        for _ in range(60):
            r=c.get(kit.market+'/api/ledger',params={'after':after,'limit':500},headers=h)
            if r.status_code==429:
                time.sleep(3); continue
            r.raise_for_status(); b=r.json()
            page=b if isinstance(b,list) else (b.get('entries') or b.get('ledger') or [])
            new=[e for e in page if isinstance(e,dict) and e.get('seq') not in seen]
            if not new: break
            for e in new:
                seen.add(e.get('seq'))
                kind=str(e.get('kind','')).lower()
                ts=num(e.get('ts'))
                d=e.get('data',{})
                if kind=='supply':
                    if ts>=since72 and isinstance(d,dict) and d.get('shop')==kit.name and d.get('qty'):
                        supply.setdefault(d.get('sku'),[]).append(num(d.get('total'))/max(num(d.get('qty')),1))
                    continue
                if 'settle' not in kind: continue
                if ts<since: continue
                if isinstance(d,dict) and d.get('sealed') and walk(d,('sku','item','product_sku')) is None:
                    if norm(d.get('shop')) not in mes: continue
                    if e['seq'] in cache: d=cache[e['seq']].get('data')
                    else:
                        rr=c.get(kit.market+'/api/ledger/sealed',params={'seq':e['seq']},headers=h)
                        if rr.status_code!=200: continue
                        bb=rr.json()
                        if isinstance(bb,list): bb=next((x for x in bb if isinstance(x,dict) and x.get('seq')==e['seq']),bb[0] if bb else None)
                        if isinstance(bb,dict) and isinstance(bb.get('data'),dict): bb=bb['data']
                        d=bb
                        if isinstance(d,dict):
                            cache[e['seq']]={'seq':e['seq'],'ts':ts,'data':d}
                            try:
                                with open(CACHE,'a',encoding='utf-8') as f: f.write(json.dumps(cache[e['seq']],ensure_ascii=False)+chr(10))
                            except Exception: pass
                    if not isinstance(d,dict): continue
                elif norm(walk(d,('shop','seller')) if isinstance(d,dict) else None) not in mes: continue
                sku=walk(d,('sku','item','product_sku')); amt=walk(d,('amount','price','paid'))
                if sku is None or amt is None: continue
                cost=walk(d,('unit_cost','cost'))
                sales.append({'sku':str(sku),'amount':num(amt),'fee':num(walk(d,('shop_fee','fee')),0.0),'cost':num(cost) if cost is not None else None})
            nx=max([e.get('seq') for e in new if isinstance(e.get('seq'),int)] or [after])
            if nx<=after: break
            after=nx
    t,i=compute(sales,units,kinds,shelf,supply,now)
    return {'table':t,'restock_items':i,'dry_run':bool(args.get('dry_run')),'note':'restock_v7를 이 restock_items로 호출'}
