def test(run,kit):
 g=run.__globals__;now=1795600000
 skus=['G058e77d0','G8226420d']+g['PRIOR'];units=[{'sku':s,'unit_id':str(i),'expires_at':now+(1000+i*1000 if i<2 else 50000),'grade':'A','cost':1000} for i,s in enumerate(skus)];prices={s:3000 for s in skus}
 a=g['make_text'](units,prices,{},now,0);b=g['make_text'](units,prices,{},now,1)
 assert a.split(' / ')[0].startswith('[inextro 동네가게] 황금사과')
 assert b.split(' / ')[0].startswith('[inextro 동네가게] 샐러드채소')
 assert a.count('등급')==4 and b.count('등급')==4 and '1,200크레딧' in a and '3,000크레딧' in a
 assert 'KST' in a and len(a)<=240 and '문의' not in a
 c=g['make_text'](units,prices,{'0':{'until':now+10}},now,0);assert c.split(' / ')[0].startswith('[inextro 동네가게] 샐러드채소')
