import json,math,time,random,collections,statistics,httpx

def cell(t):
 day=int(t//3600); h=(t%3600)/150; part=next(i for i,v in enumerate((5,9,12,14,18,21,24)) if h<v); wet=random.Random(day*7919).random()>=.8
 return (part,int(wet),int(day%5==0))
def intervals(a,b):
 while a<b-1e-7:
  day=int(a//3600); h=(a%3600)/150; edge=next(x for x in (5,9,12,14,18,21,24) if x>h+1e-9); z=min(b,day*3600+edge*150);yield a,z,cell(a+1e-5);a=z
def quant(mu,cr):
 if mu<=0:return 0
 if mu>500:raise ValueError('mu too large')
 p=math.exp(-mu);cdf=p;i=0
 while cdf<cr:
  i+=1;p*=mu/i;cdf+=p
  if i>5000:raise ValueError('quantile failed')
 return i
def top_ranks(sales,n=20):
 order=sorted(sales.items(),key=lambda kv:(-kv[1],kv[0]))[:n]
 return {sku:i+1 for i,(sku,_) in enumerate(order)}
def recommendation(n,cat,segments,ours,market,sellers,price,cost,shelf,stock):
 rate=(n+3*cat)/9;lam=rate*sum(m*sec/3600 for m,sec in segments);share=ours/market if ours and market else 0.5/max(1,sellers);mu=lam*share;cu=price*.99-210-cost
 if cu<=0:return {'q':0,'raw_q':0,'mu':mu,'cu':cu,'cr':0,'rate':rate,'share':share}
 co=cost*(.9 if shelf<=24 else .3 if shelf<=96 else .1);cr=max(.05,min(.95,cu/(cu+co)));raw=max(0,quant(mu,cr)-stock);q=max(1,raw//2) if raw else 0
 return {'q':q,'raw_q':raw,'mu':mu,'cu':cu,'cr':cr,'rate':rate,'share':share}
def run(args,kit):
 if kit.testing and 'rank_case' in args:return top_ranks(args['rank_case'])
 if kit.testing and 'test_case' in args:return recommendation(**args['test_case'])
 now=time.time();hist=json.load(open('demand_history.json',encoding='utf-8')); entries=hist['entries'];t0=min(float(e['ts']) for e in entries); start=max(t0,now-6*3600)
 h={'authorization':'Bearer '+kit.token('shop')}
 with httpx.Client(timeout=25) as c:
  cat=c.get(kit.market+'/api/catalog');cat.raise_for_status();cat=cat.json();inv=c.get(kit.market+'/api/inventory',headers=h);inv.raise_for_status();inv=inv.json();w=c.get(kit.market+'/api/restock');w.raise_for_status();w=w.json()
 products={x['sku']:x for x in cat if x.get('kind')=='food'};cnt=collections.Counter();one=collections.Counter();mine=collections.Counter();sellers6=collections.defaultdict(set);sales=collections.Counter();counts=collections.Counter();dur=collections.Counter();pr=collections.defaultdict(list)
 for a,b,key in intervals(start,now):dur[key]+=b-a
 for e in entries:
  t=float(e.get('ts',0));d=e.get('data') or {};sku=d.get('sku') or d.get('item');shop=str(d.get('shop','')).rstrip('/')
  if start<=t<=now and e.get('kind')=='settle':
   counts[cell(t)]+=1
   if sku in products:
    cnt[sku]+=1
    if t>=now-3600:one[sku]+=1;mine[sku]+=int(shop in (kit.name,str(kit.shop_url).rstrip('/')))
  if now-21600<=t<=now and sku in products and e.get('kind')=='settle':
   sales[sku]+=1;sellers6[sku].add(shop)
   try:
    a=float(d.get('amount'))
    if a>0:pr[sku].append(a)
   except Exception:pass
 total=sum(counts.values());seconds=now-start
 mult={k:((counts[k]/v)/(total/seconds) if v>=7200 and total and seconds else 1.0) for k,v in dur.items()}
 table={'start':start,'end':now,'cells':{str(k):{'market':counts[k],'seconds':v,'m':mult[k]} for k,v in dur.items()}}
 with open('demand_table.json','w',encoding='utf-8') as f:json.dump(table,f,ensure_ascii=False)
 ranks=top_ranks(sales,20)
 groups=collections.defaultdict(list)
 for sku,p in products.items():
  bits=p.get('category','').split('>');group=bits[1] if len(bits)>1 else '';groups[group].append(sku)
 units=inv.get('units',[]) if isinstance(inv,dict) else inv;stock=collections.Counter(u.get('sku') for u in units);prices=json.load(open('prices.json',encoding='utf-8'));costs=args.get('costs',{});opening=float(args.get('opens_at') or w.get('opens_at') or 0)
 if not opening:return {'error':'opens_at_missing'}
 seg=[(mult.get(k,1.0),b-a) for a,b,k in intervals(opening,opening+7200)];out=[]
 for sku,n in sales.items():
  p=products[sku];bits=p.get('category','').split('>');g=bits[1] if len(bits)>1 else '';cr=sum(cnt[x] for x in groups[g])/(6*len(groups[g]));price=prices.get(sku);price=price.get('price') if isinstance(price,dict) else price;cost=costs.get(sku);src='given'
  if cost is None:
   known=[int(u['cost']) for u in units if u.get('sku')==sku and u.get('cost') is not None]
   if known:cost=statistics.median(known);src='unit'
  if cost is None and pr[sku]:cost=0.65*statistics.median(pr[sku]);src='0.65xmedian6h'
  if not price and pr[sku]:price=round(statistics.median(pr[sku])*.95)
  if not price or cost is None or cost<=0:continue
  r=recommendation(n,cr,seg,mine[sku],one[sku],len(sellers6[sku]),float(price),float(cost),float(p.get('shelf_hours') or 720),stock[sku])
  rk=ranks.get(sku)
  if rk is None:r['q']=0;r['raw_q']=0
  out.append(dict(sku=sku,rank=rk,price=price,cost=cost,cost_src=src,shelf_hours=p.get('shelf_hours'),settles_6h=n,**r))
 return {'opens_at':opening,'horizon_s':7200,'next_opens_at':opening+1200,'items':sorted(out,key=lambda x:(-x['q'],x['rank'] or 99)),'history_start':t0,'table':table}
