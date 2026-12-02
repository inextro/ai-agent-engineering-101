def test(run,kit):
 import json,os
 ns=run.__globals__; p=ns['P']; ns['save']({'last_seq':3,'entries':[]})
 with open(p) as f: assert json.load(f)['last_seq']==3
 assert not os.path.exists(p+'.tmp')
