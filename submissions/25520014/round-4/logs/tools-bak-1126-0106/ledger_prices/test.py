import logic
def test(run,kit):
 es=[{'kind':'join','ts':1,'data':{}},{'kind':'settle','ts':2,'data':{'shop':'https://me.example.com/','item':'A','sku':'A','amount':100}},{'kind':'settle','ts':3,'data':{'shop':'x','sku':'A','amount':300}},{'kind':'settle','ts':4,'data':{'shop':'me','sku':'B','amount':50}}]
 r=logic.analyze(es,['me','https://me.example.com/.well-known/agent-card.json'])
 assert r['prices']['A']['median']==200,r
 assert r['prices']['A']['n']==2
 assert r['mine']=={'A':1,'B':1},r
 assert r['kinds']['settle']==3
 r=logic.analyze(es,['me'],{'B'})
 assert list(r['prices'])==['B']
 assert len(r['mine_list'])==1
 full=[{'seq':i,'kind':'join','ts':i,'data':{}} for i in range(1,1201)]
 def get(after):
  return [e for e in full if e['seq']>after][:500]
 got,pages=logic.fetch_all(get)
 assert len(got)==1200,len(got)
 assert got[-1]['seq']==1200
 assert pages==4,pages
 def bad(after):
  return full[:500]
 got,pages=logic.fetch_all(bad)
 assert len(got)==500 and pages==2,(len(got),pages)
