import logic
def test(run,kit):
 units=[{'unit_id':'late','sku':'G02595b69','product_name':'계란','expires_at':200},{'unit_id':'early','sku':'G02595b69','product_name':'계란','expires_at':100}]
 prices={'G02595b69':{'nested':{'price':1234}}}
 assert logic.pick('계란 있어요?',units,prices)[0]['unit_id']=='early'
 assert logic.pick('달걀 있나요',units,prices)[0]['sku']=='G02595b69'
 assert logic.priceof(prices['G02595b69'])==1234
