import time
def test(run,kit):
    cat=[{'sku':'F1','kind':'food','name':'서울우유 1L','shelf_hours':96,'wholesale':2000},
         {'sku':'G1','kind':'goods','name':'크리넥스 3겹 24롤','category':'이미용','list_price':26500,'wholesale':20000},
         {'sku':'G2','kind':'goods','name':'크리넥스 대용량 휴지','category':'이미용','list_price':60000,'wholesale':50000},
         {'sku':'G3','kind':'goods','name':'세제 3L','category':'청소/생활잡화','list_price':9000,'wholesale':7000}]
    asks=['우유 있나요','우유 주세요','우유요','휴지 있어요?','티슈 주세요','휴지 주세요','세제 주세요','세제요','세제 있나','세제','세제 2']
    r=run({'test_cat':cat,'test_asks':asks,'test_sold':{'F1':3,'G1':2,'G2':5},'test_med':{'G1':22000}},kit)
    sk=[i['sku'] for i in r['items']]
    assert 'F1' in sk and 'G1' in sk
    assert 'G2' not in sk
    g=[i for i in r['items'] if i['sku']=='G1'][0]
    assert g['q']==1 and g['cost']<=30000 and g['trial_goods']
    r0=run({'test_cat':cat,'test_asks':['세제 주세요']*5,'test_sold':{}},kit)
    assert r0['items']==[]
    r2=run({'test_cat':cat,'test_asks':asks,'test_sold':{'F1':3,'G1':2},'test_tlog':[{'sku':'F1','ts':time.time()},{'sku':'G1','ts':time.time()}]},kit)
    assert r2['items']==[]
