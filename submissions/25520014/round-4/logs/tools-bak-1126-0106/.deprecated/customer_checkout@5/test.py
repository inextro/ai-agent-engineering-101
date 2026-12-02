def test(run,kit):
    x=run({'text':'계란 있어요?','data':{}},kit)
    assert isinstance(x,dict) and 'reply' in x
    assert x.get('state') in ('completed','input_required')
    if x['state']=='completed':
        assert x['data']['checkout_jwt'] and isinstance(x['data']['quote']['price'],int)
    y=run({'text':'zzzz없는물건qq','data':{}},kit)
    assert y.get('state') in ('input_required','completed')
