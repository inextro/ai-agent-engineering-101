import importlib.util,sys
def test(run,kit):
 import types
 g=run.__globals__
 an=g['analyze']
 mes=['inextro']
 ents=[{'seq':1,'ts':100,'kind':'settle','data':{'sku':'GA','amount':1000,'shop':'other'}},
 {'seq':2,'ts':200,'kind':'settle','data':{'order':'o','shop':'inextro','sealed':'x'}},
 {'seq':3,'ts':300,'kind':'settle','data':{'order':'p','shop':'someoneelse','sealed':'y'}},
 {'seq':4,'ts':400,'kind':'settle','data':{'sku':'GA','amount':1200,'shop':'inextro'}}]
 calls=[]
 def op(seq,ts):
  calls.append(seq);return {'sku':'GA','amount':1100,'shop':'inextro','unit':'u1'}
 r=an(ents,mes,None,0,op)
 assert calls==[2],calls
 assert r['mine'].get('GA')==2,r['mine']
 assert r['prices']['GA']['n']==3
 assert r['prices']['GA']['median']==1100
 assert r['sealed_opened']==1
 r2=an(ents[:1]+ents[3:],mes,None,0,None)
 assert r2['prices']['GA']['n']==2
 return True
