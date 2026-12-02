from datetime import datetime,timezone,timedelta
def test(run,kit):
 day=datetime.now(timezone(timedelta(hours=9))).strftime('%Y-%m-%d');p={'skus':{'x':{'buy':1,'profit':100,'price':600000}}}
 a=run({'test_plan':p,'test_state':{'eq_day':day,'eq_high':5300000,'goods_stop':False}},kit);assert a['reason']=='day_loss_goods_stop' and not a['payment_attempted']
 a=run({'test_plan':p,'test_state':{'eq_day':day,'eq_high':5000000,'goods_stop':True}},kit);assert a['reason']=='day_loss_goods_stop'
 a=run({'test_plan':p,'test_equity':{'day':day,'high':5000000,'stop':True}},kit);assert a['reason']=='day_loss_goods_stop'
 a=run({'test_plan':p,'test_over':{'x':{'max':0}}},kit);assert a['refused'][0]['reason']=='override_max'
 a=run({'test_plan':p},kit);assert a['ok'] and a['payment_attempted']
