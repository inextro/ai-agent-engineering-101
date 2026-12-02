def test(run, kit):
    for args in ({}, {'sku':'G123'}, {'dry_run':True}, {'test_plan':{'skus':{'G123':{'buy':1}}}}):
        r=run(args,kit)
        assert r['ok'] is False and r['payment_attempted'] is False
