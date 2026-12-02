import time
def test(run,kit):
    now=int(time.time())
    def U(i,sku,name,g,h,cost=3000):
        return {'unit':i,'sku':sku,'name':name,'grade':g,'cost':cost,'expires_at':now+int(h*3600),'kind':'food'}
    eggs=[U('c1','Gegg','한계란 난각번호 1번 계란 20구','C',6),U('b1','Gegg','한계란 난각번호 1번 계란 20구','B',40)]
    r=run({'text':'계란 있어요?','_units':eggs},kit)
    assert r['reply'].split('\n')[0].count('B등급')==1,r
    r=run({'text':'싼 계란 있어요?','_units':eggs},kit)
    assert 'C등급' in r['reply'].split('\n')[0],r
    eggs2=[U('c2','Gegg','한계란 난각번호 1번 계란 20구','C',3),U('b2','Gegg','한계란 난각번호 1번 계란 20구','B',40),U('a2','Gegg','한계란 난각번호 1번 계란 20구','A',50)]
    r=run({'text':'계란 있어요?','_units':eggs2},kit)
    l=r['reply'].split('\n')[0]
    assert 'C등급' in l and '할인' in l,r
    eggs3=[U('c3','Gegg','한계란 20구','C',20),U('b3','Gegg','한계란 20구','B',40),U('a3','Gegg','한계란 20구','A',30)]
    r=run({'text':'계란 있어요?','_units':eggs3},kit)
    assert 'A등급' in r['reply'].split('\n')[0],r
    inv=[U('s1','Gsa','사과 3kg','B',50),U('s2','Gso','메밀소바 6인분','B',100),U('s3','Gss','쌀 상등급 2kg','B',100)]
    r=run({'text':'과일과 간편식 있나요? 상품명, 등급, 소비기한, 가격을 알려주세요','_units':inv},kit)
    assert '사과' in r['reply'] and '소바' in r['reply'] and '쌀' not in r['reply'],r
