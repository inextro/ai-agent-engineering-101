import os,json,time
def test(run,kit):
 now=int(time.time())
 units=[{'sku':'G1','name':'사과','grade':'B','cost':1000,'expires_at':now+86400*2,'unit_id':'u1','cert':'c'},{'sku':'G2','name':'소바','grade':'A','cost':2000,'expires_at':now+86400*2,'unit_id':'u2','cert':'c'}]
 lp='checkout_log_test.jsonl'
 if os.path.exists(lp):os.remove(lp)
 r=run({'text':'과일과 간편식 있나요?','_units':units,'claimed_from':'t'},kit)
 assert r['state']=='completed' and len(r['data']['checkout_jwt'])==2
 r2=run({'text':'우유 있어요?','_units':units},kit)
 assert r2['state']=='input_required' and 'missing_logged' in r2
 L=[json.loads(x) for x in open(lp,encoding='utf-8')]
 assert len(L)==2
 assert L[0]['result']=='quoted' and len(L[0]['quotes'])==2 and L[0]['buyer']=='t'
 assert set(L[0]['quotes'][0])=={'sku','name','grade','price','expires_h'}
 assert L[1]['result']=='no_match' and L[1]['quotes']==[]
 assert '_err' not in r
 os.remove(lp)
