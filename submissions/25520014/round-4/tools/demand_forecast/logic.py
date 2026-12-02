import json,math,time,statistics,collections,httpx
def norm(s):
    s=str(s or '').strip().lower().rstrip('/')
    for suf in ('/.well-known/agent-card.json','/.well-known/agent.json'):
        if s.endswith(suf):s=s[:-len(suf)]
    return s.rstrip('/')
def lines(path):
    out=[]
    try:
        for l in open(path,encoding='utf-8'):
            try:out.append(json.loads(l))
            except Exception:pass
    except Exception:pass
    return out
def compute(entries,sealed,catalog,stock,now,mes,horizon_h=6.0):
    food={c['sku']:c for c in catalog if c.get('kind')=='food' and c.get('sku')}
    t48=now-48*3600;t6=now-6*3600
    n48=collections.Counter();n6=collections.Counter();pr=collections.defaultdict(list);sup=collections.defaultdict(list);ours=collections.Counter();seen=set()
    for e in entries:
        ts=float(e.get('ts') or 0)
        if ts<t48:continue
        d=e.get('data') or {};k=str(e.get('kind','')).lower()
        sku=d.get('sku') or d.get('item')
        if k=='supply':
            try:
                if sku in food and float(d.get('qty') or 0)>0:sup[sku].append(float(d['total'])/float(d['qty']))
            except Exception:pass
            continue
        if 'settle' not in k:continue
        if d.get('sealed') and not d.get('amount'):
            continue
        if sku not in food:continue
        seen.add(e.get('seq'))
        n48[sku]+=1
        if ts>=t6:n6[sku]+=1
        try:
            a=float(d.get('amount'))
            if a>0:pr[sku].append(a)
        except Exception:pass
        if norm(d.get('shop')) in mes:ours[sku]+=1
    for s in sealed:
        ts=float(s.get('ts') or 0);d=s.get('data') or {}
        if ts<t48:continue
        sku=d.get('sku') or d.get('item')
        if sku in food:
            ours[sku]+=1
            if s.get('seq') not in seen:
                n48[sku]+=1
                if ts>=t6:n6[sku]+=1
                try:
                    a=float(d.get('amount'))
                    if a>0:pr[sku].append(a)
                except Exception:pass
    out=[]
    for sku,n in n48.items():
        c=food[sku]
        if float(c.get('shelf_hours') or 0)<=48:continue
        if not sup[sku] or not pr[sku]:continue
        cost=statistics.median(sup[sku]);price=statistics.median(pr[sku])
        cu=price*.99-210-cost
        if price<=0 or cu/price<0.05:continue
        rate=(n+n6[sku])/54.0
        share=max(0.03,min(1.0,ours[sku]/max(n,1)))
        exp=rate*horizon_h*share
        target=max(1,min(3,math.ceil(exp-1e-9)))
        held=int(stock.get(sku,0))
        q=max(0,target-held)
        out.append({'sku':sku,'q':q,'qty':q,'target':target,'held':held,'price':int(round(price)),'cost':int(round(cost)),'shelf_hours':c.get('shelf_hours'),'market_48h':n,'ours_48h':ours[sku],'rate_h':round(rate,3),'share':round(share,3),'expected':round(exp,3),'exp_profit':round(exp*cu,1),'margin':round(cu/price,3)})
    out.sort(key=lambda x:-x['exp_profit'])
    out=out[:12]
    out.sort(key=lambda x:(0 if x['held']==0 else 1,-x['exp_profit']))
    return out
def run(args,kit):
    now=args.get('now') or time.time()
    mes={norm(kit.shop_url),norm(kit.name)}
    if 'test_ledger' in args:
        it=compute(args['test_ledger'],args.get('test_sealed',[]),args['test_catalog'],args.get('test_stock',{}),now,mes)
        return {'items':it,'restock_items':[x for x in it if x['qty']>0]}
    h={'authorization':'Bearer '+kit.token('shop')}
    with httpx.Client(timeout=30) as c:
        cat=c.get(kit.market+'/api/catalog',headers=h);cat.raise_for_status();cat=cat.json()
        if isinstance(cat,dict):cat=cat.get('items') or cat.get('skus') or cat.get('catalog') or []
        inv=c.get(kit.market+'/api/inventory',headers=h);inv.raise_for_status();inv=inv.json()
        w=c.get(kit.market+'/api/restock').json()
    units=inv.get('units',[]) if isinstance(inv,dict) else inv
    stock=collections.Counter(u.get('sku') for u in units)
    items=compute(lines('ledger_cache.jsonl'),lines('sealed_sales.jsonl'),cat,stock,now,mes)
    op=float(args.get('opens_at') or w.get('opens_at') or 0)
    return {'opens_at':op,'horizon_s':21600,'next_opens_at':op+1200,'items':items,'restock_items':[x for x in items if x['qty']>0]}
