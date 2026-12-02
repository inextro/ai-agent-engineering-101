def test(run,kit):
 h=run.__globals__['held'];u=[{'sku':'G5c96ee78','name':'두부','cost':3565,'expires_at':3000},{'sku':'G5c96ee78','name':'두부','cost':2245,'expires_at':2000},{'sku':'G5c96ee78','cost':1,'expires_at':999}];x=h(u,{}, {},1000)[0];assert x['cost']==2245 and x['floor']==2478 and x['count']==3
 e=h([{'sku':'egg','cost':7514,'expires_at':2000}],{}, {},1000)[0];assert e['floor']==7800
