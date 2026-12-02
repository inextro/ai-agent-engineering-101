import time
def test(run, kit):
 e=int(time.time())+10*3600
 def U(i,s,n,c,g):return {'unit_id':i,'sku':s,'name':n,'cost':c,'expires_at':e,'grade':g}
 us=[U('u1','G1','사과',1000,'특'),U('u2','G2','메밀 소바',1500,'상'),U('u3','G3','쌀 상등급 2kg',5000,'상'),U('u4','G4','둥굴레차',800,'상'),U('u5','G5','한계란',2000,'상')]
 def n(r):
  j=(r.get('data') or {}).get('checkout_jwt')
  return 0 if j is None else (len(j) if isinstance(j,list) else 1)
 r=run({'text':'과일과 간편식 있나요? 상품명, 등급, 소비기한, 가격을 알려주세요','_units':us},kit)
 assert '사과' in r['reply'] and '소바' in r['reply'] and '쌀' not in r['reply'] and n(r)==2,r
 r=run({'text':'우유 낱개 한 팩 있어요? 용량, 가격, 등급, 소비기한','_units':us},kit)
 assert n(r)==0 and '우유' in r['reply'] and '판매 중' in r['reply'],r
 r=run({'text':'계란 한 판이랑 둥굴레차 있어요?','_units':us},kit)
 assert '한계란' in r['reply'] and '둥굴레차' in r['reply'] and '쌀' not in r['reply'] and n(r)==2,r
 r=run({'text':'차 종류 있나요','_units':us},kit)
 assert '둥굴레차' in r['reply'] and '쌀' not in r['reply'] and n(r)==1,r
