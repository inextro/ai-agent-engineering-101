def test(run,kit):
 class K:
  testing=True
  def call(self,t,a):
   return {'ok':True,'open':False,'max_sleep':60,'posted':True}
 r=run({},K())
 assert r['alerts']==[] and r['max_sleep']==60, r
 return True
