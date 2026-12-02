import time
def test(run, kit):
    units=[{'unit_id':'u1','sku':'Gtofu1','name':'두부','cost':2000,'grade':'A','expires_at':int(time.time())+20*3600}]
    r=run({'text':'사과 있어요?','_units':units,'claimed_from':'buyerX'},kit)
    assert r.get('missing_logged') is True and r['state']=='input_required'
    r2=run({'text':'두부 주세요','_units':units},kit)
    assert r2.get('missing_logged') is False and r2['state']=='completed'
