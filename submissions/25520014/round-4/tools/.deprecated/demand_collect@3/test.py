def test(run,kit):
 f=run.__globals__['append_page']; s={'last_seq':2,'entries':[]}
 assert f(s,[{'seq':3,'kind':'order'},{'seq':4,'kind':'settle','data':{'sku':'a'}}]) is True
 assert s['last_seq']==4 and len(s['entries'])==1 and s['entries'][0]['seq']==4
 try:f(s,[{'seq':4,'kind':'settle'}]);assert False
 except ValueError:pass
 t={'last_seq':0,'entries':[]}; assert f(t,[{'seq':i,'kind':'order'} for i in range(1,501)]) is False
 assert t['last_seq']==500 and not t['entries']
