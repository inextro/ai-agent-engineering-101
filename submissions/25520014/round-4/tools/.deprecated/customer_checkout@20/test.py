import time
def U(i,sku,name,g,h=30):
    return {'unit_id':'u'+str(i),'sku':sku,'product_name':name,'grade':g,'cost':1000,'expires_at':int(time.time())+h*3600}
def test(run,kit):
    addr=str(kit.address('shop'))
    base={'_log':'checkout_log_test.jsonl','claimed_from':'t'}
    us=[U(1,'Gtofu','두부 300g','B'),U(2,'Gegg','계란 10구','B'),U(3,'Gmyeol','멸치 볶음','B')]
    r=run(dict(base,text='두부와 계란 주세요',_units=us),kit)
    assert addr in r['reply'] and r['data']['shop_wallet']==addr
    assert '두부' in r['reply'] and '계란' in r['reply'] and '멸치' not in r['reply'],r['reply']
    r=run(dict(base,text='A나 B등급 과일 있어요?',_units=[U(4,'Gapple','사과 3개','C',20)]),kit)
    assert 'checkout_jwt' not in r.get('data',{}),r
    assert 'A/B' in r['reply'] and addr in r['reply']
    r=run(dict(base,text='소량 과자, 대용량은 피함',_units=[U(5,'Gsn1','과자 대용량','B'),U(6,'Gsn2','과자 소포장','B')]),kit)
    assert '대용량' not in r['reply'] and '소포장' in r['reply'],r['reply']
    r=run(dict(base,text='두부 보증 있어요?',_units=us),kit)
    assert '보증: 0시간' in r['reply'] and r['data']['warranty_hours']==0
    r=run(dict(base,text='두부 주세요',_units=us),kit)
    assert r['data'].get('checkout_jwt') and '두부' in r['reply']
