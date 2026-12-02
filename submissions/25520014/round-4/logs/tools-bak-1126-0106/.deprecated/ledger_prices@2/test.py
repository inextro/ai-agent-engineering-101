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
