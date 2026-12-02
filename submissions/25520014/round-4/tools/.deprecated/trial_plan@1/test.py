def test(run,kit):
 cat=[{'sku':'A1','kind':'food','name':'서울우유 1L','shelf_hours':96,'price':2000},{'sku':'A2','kind':'food','name':'세제','shelf_hours':96,'price':900},{'sku':'A3','kind':'food','name':'두부 300g','shelf_hours':20,'price':1500}]
 r=run({'test_cat':cat,'test_asks':['우유 있나요','우유 주세요','우유','두부','두부'],'test_sold':{'A1':3,'A3':2}},kit)
 assert [i['sku'] for i in r['items']]==['A1'] and r['items'][0]['q']==1
 r=run({'test_cat':cat,'test_asks':['우유']*5,'test_sold':{'A1':3}},kit)
 assert r['items'][0]['q']==2
 r=run({'test_cat':cat,'test_asks':['우유']*3,'test_sold':{}},kit)
 assert r['items']==[]
 r=run({'test_cat':cat,'test_asks':['우유']*3,'test_sold':{'A1':3},'test_onhand':['A1']},kit)
 assert r['items']==[]
