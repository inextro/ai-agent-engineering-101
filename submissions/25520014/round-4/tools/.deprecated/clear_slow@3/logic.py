import time,httpx,statistics,json
def calc(units,settles,now,prices):
    c6={};a6={};c1={}
    for s in settles:
        if s['ts']<now-21600:continue
        k=s['sku'];c6[k]=c6.get(k,0)+1;a6.setdefault(k,[]).append(s['amount'])
        if s['ts']>=now-3600:c1[k]=c1.get(k,0)+1
    top=set(k for k,_ in sorted(c6.items(),key=lambda x:-x[1])[:20])
    by={}
    for u in units:
        d=by.setdefault(u['sku'],{'cost':0,'left':10**12})
        d['cost']=max(d['cost'],int(u['cost']));d['left']=min(d['left'],float(u['expires_at'])-now)
    ch=[]
    for k,d in by.items():
        if k in top or c1.get(k,0)>2:continue
        fl=int(d['cost']*1.01+0.999)+210
        med=statistics.median(a6[k]) if a6.get(k) else None
        p=int(med*0.8) if med else fl
        if d['left']>=4*3600:p=max(p,fl)
        old=prices.get(k)
        if isinstance(old,dict):old=old.get('price')
        if old==p:continue
        ch.append({'sku':k,'old':old,'price':p,'reason':'느린 재고 정리: 상위20 밖, 1h 정산 %d건, 중앙값 %s'%(c1.get(k,0),med)})
    return ch
def recs_of(b):
    if isinstance(b,list):return b
    if isinstance(b,dict):
        for k in ('records','entries','ledger','items'):
            if isinstance(b.get(k),list):return b[k]
    return []
def run(args,kit):
    now=int(args.get('now') or time.time())
    if args.get('units') is not None:
        return {'changes':calc(args['units'],args.get('settles',[]),now,args.get('prices',{}))}
    h={'authorization':'Bearer '+kit.token('shop')}
    inv=httpx.get(kit.market+'/api/inventory',headers=h,timeout=30).json()
    units=[u for u in inv['units'] if u.get('kind')=='food']
    after=int(args.get('after',9000));st=[];skipped=0
    for _ in range(20):
        b=httpx.get(kit.market+'/api/ledger?after=%d&limit=500'%after,headers=h,timeout=30).json()
        recs=recs_of(b)
        if not recs:break
        for x in recs:
            if x.get('kind')=='settle':
                d=x.get('data') or {}
                sku=d.get('sku') or d.get('item')
                if d.get('amount') is None or not sku or x.get('ts') is None:
                    skipped+=1;continue
                st.append({'sku':sku,'ts':x['ts'],'amount':d['amount']})
        after=recs[-1]['seq']
        if len(recs)<500:break
    try:prices=json.load(open('prices.json',encoding='utf-8'))
    except Exception:prices={}
    return {'changes':calc(units,st,now,prices),'settles_read':len(st),'skipped':skipped}
