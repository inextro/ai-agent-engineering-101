def test(run,kit):
 now=1800000000
 def mk(sku,uid,kind,cost,exp=None,sup=None):
  u={'sku':sku,'unit_id':uid,'kind':kind,'cost':cost,'grade':'B','name':sku}
  if exp:u['expires_at']=exp
  if sup:u['supplied_at']=sup
  return u
 units=[mk('GX','g1','goods',100000,None,now-49*3600),mk('F1','f1','food',2000,now+3*3600),mk('F2','f2','food',2000,now+40*3600),mk('F3','f3','food',2000,now+41*3600)]
 prices={'GX':{'price':95210,'floor':85000,'updated':now-60,'units':{}},'F1':{'price':3000,'floor':2310,'updated':now-60,'units':{'f1':2400}},'F2':{'price':3100,'floor':2310,'updated':now-60,'units':{}},'F3':{'price':3200,'floor':2310,'updated':now-60,'units':{}}}
 t=run({'units':units,'prices':prices,'now':now},kit)['text']
 assert '95,210' in t and '2,400' in t and '3,100' in t,t
 stale={k:dict(v,updated=now-4000) for k,v in prices.items()}
 t2=run({'units':units,'prices':stale,'now':now},kit)['text']
 assert '125,000' in t2 and '2,500' in t2,t2
 assert run({'fake429':{'wait':7}},kit)['wait']==7
