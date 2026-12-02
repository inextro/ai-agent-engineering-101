def test(run,kit):
 g=run.__globals__;now=1795600000
 skus=g['PRIOR'];units=[{'sku':s,'unit_id':str(i),'expires_at':now+(10000 if i==0 else 50000),'grade':'A','cost':1000} for i,s in enumerate(skus)]
 prices={s:3000 for s in skus};text=g['make_text'](units,prices,{},now)
 assert text and text.count('등급')==4 and text.count('크레딧')==4
 assert '1,200크레딧' in text and '3,000크레딧' in text
 assert 'KST' in text and len(text)<=240 and '문의' not in text
 assert g['make_text'](units,prices,{'0':{'until':now+10}},now).count('등급')==3
