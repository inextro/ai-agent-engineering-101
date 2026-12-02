def test(run,kit):
 r=run({'now':1000,'units':[{'sku':'G12345678','kind':'goods','product_name':'냉장고','expires_at':99999}],'sales':[{'ts':999,'data':{'sku':'a','name':'사과'}}]},kit)
 d=r['card']['description'];assert '냉장고' in d and '보증 72시간, 고장 시 전액 환불' in d and '사과' in d
 assert len(d)<500 and isinstance(r['card']['capabilities'],dict)
 assert '없으면 없다고 말씀드립니다' in d
