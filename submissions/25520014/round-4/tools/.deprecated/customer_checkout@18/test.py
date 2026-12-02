import time
def U(i,sku,name,g,cost=1000,h=48):
 return {'unit_id':'u%d'%i,'sku':sku,'name':name,'grade':g,'cost':cost,'expires_at':int(time.time())+h*3600}
def test(run,kit):
 L='checkout_log_test.jsonl'
 us=[U(1,'Ga1','홍옥 사과','A'),U(2,'Ga2','부사 사과','B'),U(3,'Ga3','청사과','B'),U(4,'Gb1','구운계란 30구','B'),U(5,'Gc1','샐러드채소','C'),U(6,'Gd1','멸치','B')]
 r=run({'text':'사과 주세요','_units':us,'_log':L},kit)
 d=r['data']
 assert isinstance(d['checkout_jwt'],str),d
 assert len(d['options'])==2 and all(isinstance(o['checkout_jwt'],str) for o in d['options']),d
 assert r['state']=='completed'
 for t in ('들기름 있어요?','그릭요거트 있나요','건취나물 주세요'):
  r=run({'text':t,'_units':us,'_log':L},kit)
  assert not (r.get('data') or {}).get('checkout_jwt'),(t,r)
  assert r['reply'].startswith('none'),r
 r=run({'text':'한계란 20구','_units':[us[3],us[5]],'_log':L},kit)
 assert not (r.get('data') or {}).get('checkout_jwt'),r
 r=run({'text':'채소','_units':[us[4],us[5]],'_log':L},kit)
 assert not (r.get('data') or {}).get('checkout_jwt'),r
 r=run({'text':'구운계란 30구 주세요','_units':us,'_log':L},kit)
 assert isinstance(r['data']['checkout_jwt'],str),r
 r=run({'text':'과일','_units':us,'_log':L},kit)
 assert isinstance(r['data']['checkout_jwt'],str),r
