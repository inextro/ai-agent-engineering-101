import logic
def test(run,kit):
 es=[{'kind':'join','ts':1,'data':{}},{'kind':'settle','ts':2,'data':{'shop':'me','order':{'sku':'A','price':100}}},{'kind':'settle','ts':3,'data':{'shop':'x','sku':'A','price':300}},{'kind':'settle','ts':4,'data':{'shop':'x','sku':'B','price':50}}]
 r=logic.analyze(es,'me')
 assert r['prices']['A']['median']==200,r
 assert r['prices']['A']['n']==2
 assert r['mine']=={'A':1}
 assert r['kinds']['settle']==3
 r=logic.analyze(es,'me',{'B'})
 assert list(r['prices'])==['B']
