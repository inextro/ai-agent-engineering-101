def test(run, kit):
    for args in ({}, {'sku':'G123','median':200000,'dry_run':False}, {'sku':'G123','median':200000,'dry_run':True}):
        result = run(args, kit)
        assert result['ok'] is False
        assert result['payment_attempted'] is False
