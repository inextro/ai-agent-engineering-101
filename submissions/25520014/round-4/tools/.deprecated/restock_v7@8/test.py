import time
def test(run,kit):
    now=int(time.time())
    def U(g,h):
        return {'sku':'Ga','grade':g,'expires_at':now+h*3600}
    items=[{'sku':'Ga','q':0,'rank':1,'settles_6h':10,'stock':2,'cost':1000}]
    k={'Ga':'food'}
    r=run({'items':items,'test_kinds':k,'test_units':[U('C',28),U('C',28)]},kit)
    assert r['buys']==[('Ga',3)],r
    r=run({'items':items,'test_kinds':k,'test_units':[U('B',30),U('B',30),U('B',30)]},kit)
    assert r['buys']==[],r
    r=run({'items':items,'test_kinds':k,'test_units':[U('B',30),U('B',10),U('A',30)]},kit)
    assert r['buys']==[('Ga',1)],r
    r=run({'test_ledger':[]},kit)
    assert r['revenue_today']==0
