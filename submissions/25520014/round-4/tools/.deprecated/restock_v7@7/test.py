def test(run, kit):
    n = kit.name
    led = [
     {'kind':'join','ts':10,'data':{'name':n,'role':'shop','url':'https://old-url.trycloudflare.com'}},
     {'kind':'settle','ts':100,'data':{'sku':'A','amount':5000,'shop':'https://old-url.trycloudflare.com'}},
     {'kind':'settle','ts':101,'data':{'sku':'A','amount':3000,'shop':n}},
     {'kind':'settle','ts':102,'data':{'sku':'A','amount':9999,'shop':'https://other.trycloudflare.com'}},
    ]
    r = run({'items':[{'sku':'x','q':1}],'test_ledger':led,'since':50}, kit)
    assert r['revenue_today'] == 8000, r
    d = run({'items':[{'sku':'G1','q':2,'cost':10000,'rank':12}],'test_kinds':{'G1':'food'},'test_cost':200000,'test_rev':80000}, kit)
    assert d['net'] == 120000 and d['room'] == 30000, d
    b = run({'items':[{'sku':'G1','q':1,'cost':1000,'rank':12}],'test_kinds':{'G1':'food'},'test_balance':4399999}, kit)
    assert b['buys'] == [], b
