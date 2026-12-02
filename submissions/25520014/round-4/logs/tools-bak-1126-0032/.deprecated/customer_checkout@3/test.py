def test(run, kit):
    x=run({'text':'상품 SKU: missing','data':{}},kit)
    assert isinstance(x,dict) and 'reply' in x
    assert x.get('state') in ('rejected','input_required')
