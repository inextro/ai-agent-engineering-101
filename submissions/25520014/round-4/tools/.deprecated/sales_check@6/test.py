def test(run,kit):
 t=1795879372
 r=run({'loss_check':{'equity':4690000,'now':t,'state':{'eq_day':'2026-11-29','eq_high':4900000}}},kit)
 assert r['alert']=='day_loss' and r['state']['goods_stop'] is True
 r=run({'loss_check':{'equity':4800000,'now':t,'state':{'eq_day':'2026-11-29','eq_high':4900000}}},kit)
 assert r['alert'] is None
 r=run({'loss_check':{'equity':4000000,'now':t+86400,'state':{'eq_day':'2026-11-29','eq_high':4900000,'goods_stop':True,'goods_stop_day':'2026-11-29'}}},kit)
 assert r['alert'] is None and r['state']['goods_stop'] is False
 r=run({'events':[]},kit)
 assert r['expired']==[]
