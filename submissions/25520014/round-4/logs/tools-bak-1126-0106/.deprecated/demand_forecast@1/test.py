def test(run,kit):
 a=run({'mode':'components','n':6,'category_rate':2,'multipliers':[{'m':2,'seconds':600},{'m':1,'seconds':600}],'ours':1,'market':4,'sellers':5},kit)
 x=a['components']; assert abs(x['smoothed_rate_per_village_day']-4/3)<1e-10 and abs(x['market_lambda']-2/3)<1e-10 and abs(x['mu']-1/6)<1e-10 and not a['complete']
 b=run({'mode':'components','n':0,'category_rate':0,'multipliers':[],'ours':0,'market':0,'sellers':5},kit); assert b['components']['share']==0.1
 assert run({},kit)['complete'] is False
 try:run({'mode':'components','n':0,'category_rate':0,'multipliers':[],'ours':0,'market':0,'sellers':0},kit); assert False
 except ValueError:pass
