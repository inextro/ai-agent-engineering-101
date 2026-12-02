import httpx,json,time,statistics,datetime
STATE='sales_check_state.json'
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d.get(k),(dict,list)):return d[k]
  for v in d.values():
   r=walk(v,keys)
   if r is not None:return r
 return None
def norm(s):
 s=str(s or '').strip().lower().rstrip('/')
 for suf in ('/.well-known/agent-card.json','/.well-known/agent.json'):
  if s.endswith(suf):s=s[:-len(suf)]
 return s.rstrip('/')
def to_ts(x):
 if x is None:return None
 try:return float(x)
 except:pass
 try:return datetime.datetime.fromisoformat(str(x).replace('Z','+00:00')).timestamp()
 except:return None
def ingest(state,entries,mes,now):
 mes={norm(m) for m in mes if m};recs=state.setdefault('recs',[])
 for e in entries:
  if not isinstance(e,dict):continue
  seq=e.get('seq')
  if isinstance(seq,int) and seq>state.get('last_seq',0):state['last_seq']=seq
  if 'settle' not in str(e.get('kind','')).lower():continue
  ts=to_ts(e.get('ts')) or 0;d=e.get('data',{});sku=walk(d,('sku','item','product_sku'));pr=walk(d,('amount','price','paid'));shop=walk(d,('shop','seller'))
  if sku is None or pr is None:continue
  try:pr=int(float(pr))
  except:continue
  mine=1 if shop is not None and norm(shop) in mes else 0
  if mine:state['last_mine_ts']=max(state.get('last_mine_ts') or 0,ts)
  if ts>=now-7*3600:recs.append([ts,str(sku),pr,mine])
 state['recs']=[r for r in recs if r[0]>=now-7*3600];return state
def windows(recs,now):
 out={}
 for h in (1,3,6):
  rs=[r for r in recs if r[0]>=now-h*3600];m=[r for r in rs if r[3]]
  out[str(h)+'h']={'ours':len(m),'revenue':sum(r[2] for r in m),'market':len(rs),'share_pct':round(100.0*len(m)/len(rs),1) if rs else None}
 return out
def sku6(recs,now):
 per={}
 for r in recs:
  if r[0]<now-6*3600:continue
  p=per.setdefault(r[1],{'n':0,'ps':[],'ours':0});p['n']+=1;p['ps'].append(r[2]);p['ours']+=r[3]
 return {s:{'n':v['n'],'median':int(statistics.median(v['ps'])),'ours':v['ours']} for s,v in per.items()}
def held(units,prices,s6,now):
 g={}
 for u in units:
  sku=str(u.get('sku'));x=g.setdefault(sku,{'sku':sku,'name':u.get('name'),'count':0,'min_left_h':None,'cost':None,'_earliest':None})
  x['count']+=1;ex=to_ts(u.get('expires_at'))
  if ex is None or ex<=now:continue
  if x['_earliest'] is None or ex<x['_earliest']:
   x['_earliest']=ex;x['min_left_h']=round((ex-now)/3600,1)
   try:x['cost']=int(u['cost'])
   except:x['cost']=None
 for sku,x in g.items():
  x.pop('_earliest');base=prices.get(sku)
  if isinstance(base,dict):base=base.get('price') or base.get('base')
  c=x['cost'];floor=(c*101+99)//100+210 if c is not None and c>=0 else None
  try:base=int(base)
  except:base=int(c*1.25) if c is not None else None
  x['our_base']=max(base,floor) if base is not None and floor is not None else None;x['floor']=floor
  m=s6.get(sku,{});x['mkt_median_6h']=m.get('median');x['mkt_n_6h']=m.get('n',0);x['ours_6h']=m.get('ours',0)
  x['price_vs_median']=round(x['our_base']/m['median'],3) if x['our_base'] is not None and m.get('median') else None
 return sorted(g.values(),key=lambda v:v['sku'])
def signals(w,hl,since_min):
 s=[]
 if since_min is None or since_min>120:s.append('2시간 넘게 판매 0')
 a,b=w['1h'],w['6h']
 if a['market']>=5 and b['share_pct'] and (a['share_pct'] or 0)<b['share_pct']*0.5:s.append('시장 활발한데 1h 몫이 6h 몫의 절반 미만')
 for x in hl:
  if x['mkt_n_6h']>=6 and x['ours_6h']==0 and x['count']>0:s.append('품목 미판매: '+x['sku'])
  if x['price_vs_median'] and x['price_vs_median']>1.05:s.append('가격 중앙가 대비 높음: '+x['sku'])
 return s
def run(args,kit):
 t0=time.time();now=time.time();h={'authorization':'Bearer '+kit.token('shop')}
 try:state=json.load(open(STATE))
 except:state={'last_seq':0,'recs':[]}
 mes=[kit.name,getattr(kit,'shop_url',''),kit.market.rstrip('/')+'/shop/'+str(kit.name)];complete=False;pages=0
 while time.time()-t0<120:
  r=None
  for i in range(4):
   r=httpx.get(kit.market+'/api/ledger',params={'after':state.get('last_seq',0),'limit':500},headers=h,timeout=30)
   if r.status_code==429:time.sleep(3);continue
   break
  if r.status_code!=200:break
  b=r.json();pages+=1;page=b if isinstance(b,list) else ((b or {}).get('entries') or (b or {}).get('ledger') or []);before=state.get('last_seq',0);ingest(state,page,mes,now)
  if not page or state.get('last_seq',0)<=before or len(page)<500:complete=True;break
 inv={};units=[]
 try:inv=httpx.get(kit.market+'/api/inventory',headers=h,timeout=20).json();units=inv.get('units') or []
 except Exception as e:inv={'error':str(e)}
 bal=walk(inv,('balance','credits'))
 try:prices=json.load(open('prices.json'))
 except:prices={}
 rank=None;total=None
 try:
  bd=httpx.get(kit.market+'/api/board',headers=h,timeout=20).json();shops=bd if isinstance(bd,list) else (bd.get('shops') or bd.get('board') or []);total=len(shops)
  for i,sh in enumerate(shops):
   if isinstance(sh,dict) and sh.get('name')==kit.name:rank=sh.get('rank') or i+1
 except:pass
 w=windows(state['recs'],now);s6=sku6(state['recs'],now);hl=held(units,prices,s6,now);lm=state.get('last_mine_ts');since=round((now-lm)/60) if lm else None;prev={'rank':state.get('prev_rank'),'balance':state.get('prev_balance')}
 out={'complete':complete,'pages':pages,'last_seq':state.get('last_seq'),'windows':w,'held':hl,'since_last_sale_min':since,'rank':rank,'total':total,'balance':bal,'prev':prev,'balance_change':(bal-prev['balance']) if isinstance(bal,(int,float)) and isinstance(prev['balance'],(int,float)) else None,'signals':signals(w,hl,since) if complete else ['원장 미완독(다음 실행에서 이어 읽음)']}
 state['prev_rank']=rank;state['prev_balance']=bal;state['prev_ts']=now
 if not kit.testing:json.dump(state,open(STATE,'w'))
 return out
