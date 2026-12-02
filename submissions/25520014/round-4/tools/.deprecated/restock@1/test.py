def test(run, kit):
    r = run({"items":[{"sku":"G0467ce40","qty":2}]}, kit)
    assert isinstance(r, dict)
