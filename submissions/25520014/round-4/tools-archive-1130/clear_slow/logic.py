import time,httpx,statistics,json
FREE='G8a95d20e'
MAXPAGES=100
CACHE='sealed_sales.jsonl'
def calc(units,settles,now,prices):
    c6={};a6={};c1={}
    for s in settles:
        if s['ts']<now-21600:continue
        k=s['sku'];c6[k]=c6.get(k,0)+1;a6.setdefault(k,[]).append(s['amount'])
        if s['ts']>=now-3600:c1[k]=c1.get(k,0)+1
    top=set(k for k,_ in sorted(c6.items(),key=lambda x:-x[1])[:20])
    by={}
    for u in units:
        d=by.setdefault(u['sku'],{'cost':0,'left':10**12,'n':0,'name':u.get('name','')})
        d['n']+=1;d['cost']=max(d['cost'],int(u['cost']));d['left']=min(d['left'],float(u['expires_at'])-now)
    ch=[]
    for k,d in by.items():
        if k in top or c1.get(k,0)>2:continue
        fl=int(d['cost']*1.01+0.999)+210
        med=statistics.median(a6[k]) if a6.get(k) else None
        p=int(med*0.8) if med else fl
        if k==FREE:
            fl=int(p*0.01)+212
            p=max(p,fl)
        elif d['left']>=4*3600:p=max(p,fl)
        old=prices.get(k)
        if isinstance(old,dict):old=old.get('price')
        if old is None:old=int(d['cost']*1.25+0.5)
        p=min(old,p)
        if p>=old:continue
        ch.append({'sku':k,'name':d['name'],'units':d['n'],'old':old,'price':p,'floor':fl,'c1':c1.get(k,0),'exp_h':round(d['left']/3600,1),'reason':'느린 재고 정리 v8: 상위20 밖, 1h 정산 %d건, 중앙값 %s'%(c1.get(k,0),med)})
    return ch
def recs_of(b):
    if isinstance(b,list):return b
    if isinstance(b,dict):
        for k in ('records','entries','ledger','items'):
            if isinstance(b.get(k),list):return b[k]
    return []
def collect(recs,me,opener,st):
    skipped=0
    for x in recs:
        if x.get('kind')!='settle':continue
        d=x.get('data') or {}
        if d.get('sealed') and not (d.get('sku') or d.get('item')):
            if str(d.get('shop'))!=me or opener is None:continue
            d=opener(x.get('seq'),x.get('ts'))
            if not isinstance(d,dict):skipped+=1;continue
        sku=d.get('sku') or d.get('item')
        if d.get('amount') is None or not sku or x.get('ts') is None:
            skipped+=1;continue
        st.append({'sku':sku,'ts':x['ts'],'amount':d['amount']})
    return skipped
def load_cache():
    c={}
    try:
        for l in open(CACHE,encoding='utf-8'):
            try:
                o=json.loads(l);c[o['seq']]=o
            except Exception:pass
    except Exception:pass
    return c
def run(args,kit):
    now=int(args.get('now') or time.time())
    if args.get('units') is not None:
        return {'changes':calc(args['units'],args.get('settles',[]),now,args.get('prices',{})),'maxpages':MAXPAGES}
    h={'authorization':'Bearer '+kit.token('shop')}
    cache=load_cache()
    def opener(seq,ts):
        if seq in cache:return cache[seq].get('data')
        try:
            r=httpx.get(kit.market+'/api/ledger/sealed',params={'seq':seq},headers=h,timeout=30)
            if r.status_code!=200:return None
            b=r.json()
        except Exception:return None
        d=b.get('data') if isinstance(b,dict) and isinstance(b.get('data'),dict) else b
        if not isinstance(d,dict):return None
        cache[seq]={'seq':seq,'ts':ts,'data':d}
        if not kit.testing:
            try:
                with open(CACHE,'a',encoding='utf-8') as f:f.write(json.dumps(cache[seq],ensure_ascii=False)+'\n')
            except Exception:pass
        return d
    inv=httpx.get(kit.market+'/api/inventory',headers=h,timeout=30).json()
    units=[u for u in inv['units'] if u.get('kind')=='food']
    after=int(args.get('after',9000));st=[];skipped=0;pages=0
    for _ in range(MAXPAGES):
        b=httpx.get(kit.market+'/api/ledger?after=%d&limit=500'%after,headers=h,timeout=30).json()
        recs=recs_of(b);pages+=1
        if not recs:break
        skipped+=collect(recs,kit.name,opener,st)
        after=recs[-1]['seq']
        if len(recs)<500:break
    try:prices=json.load(open('prices.json',encoding='utf-8'))
    except Exception:prices={}
    ch=calc(units,st,now,prices)
    if args.get('apply',True) and not kit.testing and ch:
        try:log=json.load(open('price_log.json',encoding='utf-8'))
        except Exception:log=[]
        t=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(now+32400))
        lines=[]
        for c in ch:
            old=prices.get(c['sku'])
            if isinstance(old,dict):old['price']=c['price']
            else:prices[c['sku']]=c['price']
            log.append({'time':t,'ts':now,'sku':c['sku'],'old':c['old'],'new':c['price'],'reason':c['reason']})
            lines.append('%s | %s | units %s | old %s | new %s | floor %s | 1h settles %s | expiry %sh'%(c['sku'],c['name'],c['units'],c['old'],c['price'],c['floor'],c['c1'],c['exp_h']))
        json.dump(prices,open('prices.json','w',encoding='utf-8'),ensure_ascii=False)
        json.dump(log,open('price_log.json','w',encoding='utf-8'),ensure_ascii=False)
        with open('logs/ops.log','a',encoding='utf-8') as f:
            f.write('[%s KST] [clear_slow v8]\n'%t+'\n'.join(lines)+'\n')
    return {'changes':ch,'settles_read':len(st),'skipped':skipped,'pages':pages}
