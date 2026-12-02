def test(run,kit):
 g=run.__globals__;assert g['cell'](498783*3600)[1]==0
 assert g['quant'](0,0.5)==0 and g['quant'](1,.5)==1
 case={'n':60,'cat':1,'segments':[(1,1200)],'ours':3,'market':10,'sellers':2,'price':3000,'cost':1000,'shelf':24,'stock':0}
 r=run({'test_case':case},kit);assert r['q']>=1 and r['mu']>0 and 0.05<=r['cr']<=.95
 case['price']=100;assert run({'test_case':case},kit)['q']==0
 case['price']=3000;case['stock']=100;assert run({'test_case':case},kit)['q']==0
 assert sum(b-a for a,b,k in g['intervals'](3590,4810))==1220
