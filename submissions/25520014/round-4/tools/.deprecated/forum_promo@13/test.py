def test(run,kit):
 now=1800000000
 units=[{'sku':'g1','unit':'1','kind':'goods','grade':'A','cost':1000,'name':'가전1'}, {'sku':'g2','unit':'2','kind':'goods','grade':'A','cost':1000,'name':'가전2'}, {'sku':'u','unit':'3','kind':'food','grade':'C','cost':1000,'name':'임박','expires_at':now+3600}, {'sku':'f','unit':'4','kind':'food','grade':'B','cost':1000,'name':'식품','expires_at':now+50000}]
 t=run({'units':units,'now':now,'top':['f']},kit)['text']
 assert t and t.index('가전1')<t.index('임박')<t.index('가전2') and len(t)<240
 assert run({'fake429':{'wait':77}},kit)['wait']==77