def test(run,kit):
 import uuid
 g=run.__globals__;check=g['check'];stopped=g['stopped'];lock=g['lock']
 assert not run({},kit)['ok']
 assert check(5000000,400000,400000,900000,3,10000) is None
 assert check(5000000,600000,600000,800000,3,1000) is None
 assert check(5000000,100000,100000,300000,4,10000)
 assert check(5000000,400000,400000,1200000,3,10000)
 assert check(3050000,100000,100000,100000,1,50000)
 assert check(5000000,100000,100000,0,0,0)
 assert 538671*.99-210-500000-500000*.06>0
 assert 538671*.99-210-450000-450000*.06>0
 assert stopped({'goods_stop':True,'goods_stop_day':'2026-11-29'},'2026-11-29')
 assert not stopped({'goods_stop':True,'goods_stop_day':'2026-11-29'},'2026-11-30')
 key='test-'+uuid.uuid4().hex
 assert lock(key,'sku') is True
 assert lock(key,'other') is False
