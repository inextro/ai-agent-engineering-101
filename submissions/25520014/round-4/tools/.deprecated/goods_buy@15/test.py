def _plan(rows):
 return {'skus':{k:{'buy':1,'profit':p,'price':600000} for k,p in rows}}
def test(run,kit):
 a=run({'test_plan':_plan([('a',3),('b',2),('c',1)])},kit);assert a['ok'] and [b['sku'] for b in a['bought']]==['a','b','c']
 b=run({'test_plan':_plan([('a',3),('b',2),('c',1)]),'test_units':[{'kind':'goods','sku':'z','cost':700000}]},kit);assert len(b['bought'])==2 and any(r['reason']=='goods_cost_limit' for r in b['refused'])
 c=run({'test_plan':_plan([('a',3),('b',2),('c',1)]),'test_quotes':{'a':False}},kit);assert [x['sku'] for x in c['bought']]==['b','c']
 d=run({'test_plan':_plan([('a',3)]),'test_over':{'a':{'max':0}}},kit);assert not d['ok'] and d['refused'][0]['reason']=='override_max'
 e=run({'test_plan':_plan([('a',3)]),'test_bal':3200000},kit);assert not e['ok'] and e['refused'][0]['reason']=='balance_floor'
 f=run({'test_plan':{'skus':{'a':{'buy':3,'profit':5,'price':600000}}}},kit);assert len(f['bought'])==3
 q={'total':236000,'storage':160000,'pay':{'to':'0x'+'0'*40,'wei':1},'quote':'q'}
 g=run({'test_plan':{'skus':{'a':{'buy':1,'profit':1,'price':103000}}},'test_quote':q},kit);assert g['ok'] and g['bought'][0]['item_cost']==76000 and g['bought'][0]['storage']==160000
 h=run({'test_plan':{'skus':{'a':{'buy':1,'profit':1,'price':103000}}},'test_quote':q,'test_bal':3200000},kit);assert not h['ok'] and h['refused'][0]['reason']=='balance_floor'
 x=run({'test_rl':{'responses':[[429,{'wait':2}],[402,{'total':1}]],'closes_in':100}},kit)
 assert x['http']==402 and x['retries']==1 and x['calls']==2 and x['reason'] is None,x
 y=run({'test_rl':{'responses':[[429,{'wait':1}]],'closes_in':100}},kit)
 assert y['reason']=='rate_limited' and y['retries']==3 and y['calls']==4,y
 z=run({'test_rl':{'responses':[[429,{'wait':1}],[402,{}]],'closes_in':5}},kit)
 assert z['reason']=='rate_limited' and z['retries']==0 and z['calls']==1,z
