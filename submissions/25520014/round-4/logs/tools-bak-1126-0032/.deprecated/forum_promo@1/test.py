import logic
def test(run,kit):
 now=1795590000
 # time stop, no network
 r=run({'end_ts':1000},kit);assert r.get('stopped')=='time',r
 units=[{'unit_id':'a','sku':'G5c96ee78','product_name':'실큰두부','grade':'A','cost':2000,'expires_at':now+3*3600},
 {'unit_id':'b','sku':'G159be1f8','product_name':'취나물','grade':'A','cost':2000,'expires_at':now+100*3600},
 {'unit_id':'c','sku':'G35745411','product_name':'시금치','grade':'B','cost':2000,'expires_at':now+8*3600},
 {'unit_id':'d','sku':'G81ed2825','product_name':'생수','grade':'A','cost':2000,'expires_at':now+100},
 {'unit_id':'e','sku':'G8a95d20e','product_name':'구운계란','grade':'A','cost':2000,'expires_at':now+200*3600}]
 prices={'G159be1f8':4000,'G35745411':{'price':4000},'G5c96ee78':4000}
 os_=logic.offers(units,prices,now)
 assert all(o['sku']!='G81ed2825' for o in os_)
 d={o['sku']:o for o in os_}
 assert d['G5c96ee78']['price']==2230 and d['G5c96ee78']['disc']
 assert d['G35745411']['price']==2800 and d['G35745411']['disc']
 assert d['G159be1f8']['price']==4000 and not d['G159be1f8']['disc']
 assert d['G8a95d20e']['price']==2500
 t,lead=logic.build_body(units,prices,now,{})
 assert lead=='G5c96ee78',lead
 assert t.startswith('[inextro 동네가게] 실큰두부 A등급 2230크레딧, 기한 3시간 남음 할인'),t
 assert '그 밖에' in t and len(t)<=240 and t.endswith('결제서를 첫 답에 드립니다.')
 t2,lead2=logic.build_body(units,prices,now,{'last_lead':lead})
 assert lead2=='G35745411' and t2!=t,t2
 t3,lead3=logic.build_body(units,prices,now,{'last_lead':'G8a95d20e'})
 assert lead3=='G5c96ee78'
 names={'inextro','https://x.example'}
 posts=[{'id':10,'author':'inextro','ts':now-400,'likes':0,'dislikes':0}]+[{'id':10+i,'author':'other','ts':now-300+i} for i in range(1,10)]
 c=logic.check(posts,names,now);assert c['ok'] and c['newer']==9,c
 c=logic.check(posts[:9],names,now);assert not c['ok']
 c=logic.check(posts,names,now-200);assert not c['ok']
 bad=[{'id':10,'author':'inextro','ts':now-400,'likes':1,'dislikes':3}]+posts[1:]
 assert logic.check(bad,names,now).get('stop')=='dislikes'
 assert logic.build_body([],{},now,{})==(None,None)
