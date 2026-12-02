import logic
def test(run,kit):
 p={'A':{'price':7083,'cost':5000},'B':3464,'C':{'sale_price':2740},'D':9999}
 n,log=logic.apply(p,[{'sku':'A','price':6500,'reason':'r'},{'sku':'B','price':2700,'reason':'r'},{'sku':'C','price':2500,'reason':'r'}],1795596611)
 assert n['A']=={'price':6500,'cost':5000},n
 assert n['B']==2700 and n['C']=={'sale_price':2500} and n['D']==9999
 assert [(x['sku'],x['old'],x['new']) for x in log]==[('A',7083,6500),('B',3464,2700),('C',2740,2500)]
 assert p['A']['price']==7083
 assert log[0]['reason']=='r' and 'UTC' in log[0]['time']
 r=run({'changes':[]},kit);assert 'error' in r
 r=run({'changes':[{'sku':'X','price':100,'reason':'t'}],'dry_run':True},kit);assert r['changed'][0]['new']==100
