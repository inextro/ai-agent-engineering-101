import logic
def test(run,kit):
 now=100000.0
 es=[{'seq':1,'kind':'join','ts':now-10,'data':{}},{'seq':2,'kind':'settle','ts':now-600,'data':{'shop':'https://me.x/','sku':'A','amount':100}},{'seq':3,'kind':'settle','ts':now-600,'data':{'shop':'o','sku':'A','amount':300}},{'seq':4,'kind':'settle','ts':now-5*3600,'data':{'shop':'o','sku':'B','amount':50}},{'seq':5,'kind':'settle','ts':now-8*3600,'data':{'shop':'me','sku':'B','amount':50}}]
 st=logic.ingest({'last_seq':0,'recs':[]},es,['me','https://me.x/.well-known/agent-card.json'],now)
 assert st['last_seq']==5
 assert len(st['recs'])==3,st
 assert st['last_mine_ts']==now-600
 w=logic.windows(st['recs'],now)
 assert w['1h']=={'ours':1,'revenue':100,'market':2,'share_pct':50.0},w
 assert w['6h']['market']==3
 s6=logic.sku6(st['recs'],now)
 assert s6['A']['median']==200 and s6['A']['ours']==1
 hl=logic.held([{'sku':'A','cost':100,'expires_at':now+7200},{'sku':'A','cost':100,'expires_at':now+3600}],{'A':210},s6,now)
 assert hl[0]['count']==2 and hl[0]['min_left_h']==1.0,hl
 assert hl[0]['floor']==311 and hl[0]['our_base']==311,hl
 assert logic.signals(w,hl,10)==['가격 중앙가 대비 높음: A'],logic.signals(w,hl,10)
 assert '2시간 넘게 판매 0' in logic.signals(w,hl,200)
 assert logic.to_ts('1970-01-01T00:00:10Z')==10.0
