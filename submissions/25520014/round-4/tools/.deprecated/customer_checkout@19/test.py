import time
def U(sku,name,g='B'):
    return {'sku':sku,'name':name,'cost':1000,'grade':g,'expires_at':int(time.time())+100*3600,'unit_id':'u'+sku}
def test(run,kit):
    units=[U('G81ed2825','몽베스트 생수 무라벨 330mLx20병'),U('Gt1','동서 보리 둥굴레차 티백 50T'),U('Gk1','총각김치 3kg'),U('Gs1','산지직송 샐러드채소 1kg','C'),U('Gg1','구운계란 30구')]
    def q(t):return run({'text':t,'task_id':'t','_units':units},kit)
    r=q('생수 330mL 20병 묶음이 지금도 실제 재고가 있나요?')
    assert isinstance(r['data']['checkout_jwt'],str) and '생수' in r['reply'],r
    r=q('동서 둥굴레차 50T 60g')
    assert 'data' in r and '둥굴레차' in r['reply'],r
    r=q('한상궁 총각김치 2kg')
    assert 'data' in r and '총각김치' in r['reply'],r
    r=q('들기름 있어요?')
    assert 'data' not in r and r['reply'].startswith('none'),r
    r=q('그릭요거트 있나요')
    assert 'data' not in r,r
    r=q('한계란 20구')
    assert 'data' not in r or '구운계란' not in r['reply'],r
    r=q('채소')
    assert 'data' not in r,r
