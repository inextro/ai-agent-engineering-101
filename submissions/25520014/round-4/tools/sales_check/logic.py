import httpx,json,time,statistics,datetime
STATE='sales_check_state.json'
SEALED='sealed_sales.jsonl'
def parse_sealed(b,seq):
 if isinstance(b,list):
  pick=None
  for x in b:
   if isinstance(x,dict) and x.get('seq')==seq:pick=x;break
  if pick is None:
   pick=next((x for x in b if isinstance(x,dict)),None)
  b=pick
 if isinstance(b,dict) and isinstance(b.get('data'),dict):return b['data']
 if isinstance(b,dict):return b
 return None
def day_loss(state,eq,now):
 day=datetime.datetime.utcfromtimestamp(now+32400).strftime('%Y-%m-%d')
 if state.get('eq_day')!=day:
  state['eq_day']=day;state['eq_high']=eq;state['goods_stop']=False
 state['eq_high']=max(state.get('eq_high',eq),eq)
 if eq<=state['eq_high']-200000:
  state['goods_stop']=True;state['goods_stop_day']=day;return 'day_loss'
 if state.get('goods_stop') and state.get('goods_stop_day')==day:return 'day_loss'
 return None
def walk(d,keys):
 if isinstance(d,dict):
  for k in keys:
   if d.get(k) is not None and not isinstance(d.get(k),(dict,list)):return d[k]
  for v in d.values():
   x=walk(v,keys)
   if x is not None:return x
 return None
def norm(s):
 s=str(s or '').strip().lower().rstrip('/')
 for suf in ('/.well-known/agent-card.json','/.well-known/agent.json'):
  if s.endswith(suf):s=s[:-len(suf)]
 return s.rstrip('/')
def ts(x):
 try:return float(x)
 except:
  try:return datetime.datetime.fromisoformat(str(x).replace('Z','+00:00')).timestamp()
  except:return None
def exp_items(page,mes,seen):
 out=[]
 for e in page:
  seq=e.get('seq')
  if 'expire' not in str(e.get('kind','')).lower() or not isinstance(seq,int) or seq<=seen:continue
  d=e.get('data',{});shop=walk(d,('shop','seller'))
  if shop is None or norm(shop) not in mes:continue
  try:u=int(float(walk(d,('units','qty','quantity','count')) or 1))
  except:u=1
  try:c=int(float(walk(d,('cost','unit_cost'))))
  except:c=0
  out.append({'seq':seq,'sku':walk(d,('sku','item')),'name':walk(d,('name','title')),'units':u,'cost':c})
 return out
def settle_rec(e,mes,opener):
 if 'settle' not in str(e.get('kind','')).lower():return None
 d=e.get('data',{});t=ts(e.get('ts')) or 0
 shop=walk(d,('shop','seller'));sku=walk(d,('sku','item','product_sku'))
 if sku is None and isinstance(d,dict) and d.get('sealed') is not None:
  if shop is None or norm(shop) not in mes:return None
  o=opener(e.get('seq'))
  if not isinstance(o,dict):return None
  d=o;sku=walk(d,('sku','item','product_sku'))
 price=walk(d,('amount','price','paid'))
 try:price=int(float(price))
 except:return None
 if sku is None:return None
 mine=int(norm(shop) in mes) if shop is not None else 0
 return [t,str(sku),price,mine]
def load_cache():
 c={}
 try:
  for line in open(SEALED,encoding='utf-8'):
   try:
    x=json.loads(line);c[x['seq']]=x['data']
   except:pass
 except:pass
 return c
def run(args,kit):
 if 'sealed_parse' in args:return {'parsed':parse_sealed(args['sealed_parse'],args.get('seq'))}
 now=time.time();start=now;h={'authorization':'Bearer '+kit.token('shop')}
 mes={norm(x) for x in [kit.name,getattr(kit,'shop_url',''),kit.market.rstrip('/')+'/shop/'+str(kit.name)] if x}
 if isinstance(args.get('loss_check'),dict):
  lc=args['loss_check'];st=lc.get('state') or {};a=day_loss(st,lc['equity'],lc['now']);return {'alert':a,'state':st}
 if isinstance(args.get('events'),list):
  ex=exp_items(args['events'],mes,0);return {'expired':ex,'expired_cost_total':sum(x['cost']*x['units'] for x in ex)}
 errors=[];cache={} if kit.testing else load_cache();newly=[];pend_new=[]
 def opener(seq):
  if seq in cache:return cache[seq]
  if kit.testing:
   return (args.get('sealed_stub') or {}).get(seq)
  try:
   r=httpx.get(kit.market+'/api/ledger/sealed',params={'seq':seq},headers=h,timeout=20);r.raise_for_status();b=r.json()
   o=parse_sealed(b,seq)
   if not isinstance(o,dict):raise ValueError('shape')
   cache[seq]=o;newly.append({'seq':seq,'ts':int(time.time()),'data':o});return o
  except Exception as ex:
   errors.append('sealed %s: %s'%(seq,str(ex)[:100]));pend_new.append(seq);return None
 if isinstance(args.get('settle_events'),list):
  recs=[settle_rec(e,mes,opener) for e in args['settle_events']];recs=[r for r in recs if r]
  return {'recs':recs,'ours':sum(r[3] for r in recs),'revenue':sum(r[2] for r in recs if r[3]),'errors':errors}
 try:state=json.load(open(STATE))
 except:state={'last_seq':0,'recs':[]}
 recs=state.setdefault('recs',[]);complete=False;pages=0;expired=[]
 for seq in list(state.get('pending_sealed',[]))[:50]:
  r=settle_rec({'kind':'settle','seq':seq,'ts':now,'data':{'sealed':1,'shop':kit.name}},mes,opener)
  if r:
   recs.append(r);state['last_mine_ts']=max(state.get('last_mine_ts') or 0,r[0])
  else:pend_new.append(seq)
 state['pending_sealed']=[]
 while time.time()-start<120:
  try:
   for i in range(4):
    r=httpx.get(kit.market+'/api/ledger',params={'after':state.get('last_seq',0),'limit':500},headers=h,timeout=25)
    if r.status_code!=429:break
    time.sleep(3)
   r.raise_for_status();b=r.json();page=b if isinstance(b,list) else (b.get('entries') or b.get('ledger') or []);pages+=1;before=state.get('last_seq',0)
   expired+=exp_items(page,mes,state.get('exp_seq',0))
   for e in page:
    seq=e.get('seq')
    if isinstance(seq,int) and seq>state.get('last_seq',0):state['last_seq']=seq
    rec=settle_rec(e,mes,opener)
    if not rec:continue
    t=rec[0]
    if rec[3]:state['last_mine_ts']=max(state.get('last_mine_ts') or 0,t)
    if t>=now-7*3600:recs.append(rec)
   state['exp_seq']=max(state.get('exp_seq',0),state['last_seq'])
   if not page or state.get('last_seq',0)<=before or len(page)<500:complete=True;break
  except Exception as e:errors.append('ledger: '+str(e));break
 state['pending_sealed']=sorted(set(pend_new))[-200:]
 if newly and not kit.testing:
  try:
   with open(SEALED,'a',encoding='utf-8') as f:
    for x in newly:f.write(json.dumps(x,ensure_ascii=False)+chr(10))
  except Exception as ex:errors.append('cache write: '+str(ex)[:80])
 recs[:]=[r for r in recs if r[0]>=now-7*3600]
 def get(path):
  try:
   r=httpx.get(kit.market+path,headers=h,timeout=20);r.raise_for_status();return r.json()
  except Exception as e:errors.append(path+': '+str(e));return {}
 inv=get('/api/inventory');bd=get('/api/board');v=get('/api/village');village={k:v.get(k) for k in ('day','weekday','part','weather','market_day','payday','wanting_to_come')}
 try:prices=json.load(open('prices.json'))
 except:prices={}
 windows={}
 for hour in (1,3,6):
  rs=[r for r in recs if r[0]>=now-hour*3600];mine=[r for r in rs if r[3]];windows[str(hour)+'h']={'ours':len(mine),'revenue':sum(r[2] for r in mine),'market':len(rs),'share_pct':round(100*len(mine)/len(rs),1) if rs else None}
 per={}
 for t,sku,p,m in recs:
  if t>=now-21600:
   x=per.setdefault(sku,{'ps':[],'ours':0});x['ps'].append(p);x['ours']+=m
 groups={}
 for u in inv.get('units',[]):
  sku=str(u.get('sku'));x=groups.setdefault(sku,{'sku':sku,'name':u.get('name'),'count':0,'min_left_h':None,'cost':None,'earliest':None});x['count']+=1;ex=ts(u.get('expires_at'))
  if ex and ex>now and (x['earliest'] is None or ex<x['earliest']):
   x['earliest']=ex;x['min_left_h']=round((ex-now)/3600,1)
   try:x['cost']=int(u['cost'])
   except:x['cost']=None
 held=[]
 for sku,x in sorted(groups.items()):
  x.pop('earliest');c=x['cost'];floor=(c*101+99)//100+210 if c is not None and c>=0 else None;base=prices.get(sku)
  if isinstance(base,dict):base=base.get('price') or base.get('base')
  try:base=int(base)
  except:base=int(c*1.25) if c is not None else None
  x['our_base']=max(base,floor) if base is not None and floor is not None else None;x['floor']=floor;p=per.get(sku,{'ps':[],'ours':0});med=int(statistics.median(p['ps'])) if p['ps'] else None;x.update(mkt_median_6h=med,mkt_n_6h=len(p['ps']),ours_6h=p['ours'],price_vs_median=round(x['our_base']/med,3) if x['our_base'] is not None and med else None);held.append(x)
 shops=bd if isinstance(bd,list) else (bd.get('shops') or bd.get('board') or []);rank=next((s.get('rank') or i+1 for i,s in enumerate(shops) if isinstance(s,dict) and s.get('name')==kit.name),None);bal=walk(inv,('balance','credits'));prev={'rank':state.get('prev_rank'),'balance':state.get('prev_balance')};lm=state.get('last_mine_ts');since=round((now-lm)/60) if lm else None
 alert=None;equity=None
 if isinstance(bal,(int,float)) and inv.get('units') is not None:
  stock=0
  for u in inv.get('units',[]):
   try:stock+=int(u.get('cost') or 0)
   except:pass
  equity=bal+stock;alert=day_loss(state,equity,now)
 history=state.setdefault('village_history',[]);same=[o for o in history if o.get('day')==village['day'] and o.get('part')==village['part'] and o.get('weather')==village['weather'] and o.get('ts',0)<now];prior=min(same,key=lambda x:x['ts']) if same else None;comparison=None;signals=[]
 if prior and complete:
  rs=[r for r in recs if r[0]>prior['ts']];mine=[r for r in rs if r[3]];comparison={'minutes':round((now-prior['ts'])/60,1),'ours':len(mine),'market':len(rs),'share_pct':round(100*len(mine)/len(rs),1) if rs else None,'prior_wanting_to_come':prior.get('wanting_to_come')}
  if comparison['minutes']>=5 and isinstance(village['wanting_to_come'],(int,float)) and village['wanting_to_come']>=30 and isinstance(prior.get('wanting_to_come'),(int,float)) and prior['wanting_to_come']>=30 and len(rs)>=5 and not mine:signals.append('수요 충분한 동일 마을 시간 관측 중 우리 판매 0')
 if not complete:signals.append('원장 미완독(다음 실행에서 이어 읽음)')
 if errors:signals.append('도구 데이터 조회 오류')
 if expired:signals.append('폐기 %d건'%len(expired))
 if newly:signals.append('봉인 판매 %d건 열어 집계'%len(newly))
 if alert:signals.append('[경보] 하루 손실 200,000 이상: 가전 입고 중지')
 history.append(dict(village,ts=now));state['village_history']=[x for x in history if x.get('ts',0)>=now-7*86400][-3000:];state.update(prev_rank=rank,prev_balance=bal,prev_ts=now)
 if not kit.testing:
  with open(STATE,'w') as f:json.dump(state,f,ensure_ascii=False)
 return {'complete':complete,'pages':pages,'last_seq':state.get('last_seq'),'windows':windows,'held':held,'since_last_sale_min':since,'rank':rank,'total':len(shops),'balance':bal,'equity':equity,'eq_high':state.get('eq_high'),'alert':alert,'prev':prev,'balance_change':bal-prev['balance'] if isinstance(bal,(int,float)) and isinstance(prev['balance'],(int,float)) else None,'village':village,'same_village_period':comparison,'signals':signals,'errors':errors,'expired':expired,'expired_cost_total':sum(x['cost']*x['units'] for x in expired),'sealed_opened':len(newly),'sealed_pending':len(state['pending_sealed'])}
