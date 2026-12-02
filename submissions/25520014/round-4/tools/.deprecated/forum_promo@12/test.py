def test(run,kit):
 f=run.__globals__['line'];n=1000000
 food={'cost':10000,'kind':'food','grade':'B'}
 assert '10,710원' in f(food,n+14400,{'x':1000},n,'x')
 assert '400원' in f(food,n+14399,{'x':1000},n,'x')
 assert '10,710원' in f(food,n+50000,{'x':1000},n,'x')
 goods={'cost':10000,'kind':'goods','grade':'A','supplied_at':n-3600}
 assert '10,360원' in f(goods,n+99999,{'x':1000},n,'x')
 assert run({'fake429':{'wait':12}},kit)['wait']==12
