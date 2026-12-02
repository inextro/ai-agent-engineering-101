def test(run, kit):
    assert run({'tool':'../x','start':0,'length':1},kit)['error'] == 'invalid tool'
    assert run({'tool':'restock','start':0,'length':4001},kit)['error'] == 'invalid range'
    x = run({'tool':'restock','start':0,'length':100},kit)
    assert 'content' in x or 'error' in x
