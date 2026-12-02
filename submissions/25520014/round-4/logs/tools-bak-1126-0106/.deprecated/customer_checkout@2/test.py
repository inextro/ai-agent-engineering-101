def test(run, kit):
    x=run({'text':'상품 SKU: missing, 수량: 1','data':{}},kit)
    assert isinstance(x,dict)
    assert 'reply' in x
    assert x.get('state') in ('rejected','input_required')
