import logic
def test(run,kit):
 now=1000000
 units=[{'unit_id':'t1','sku':'G5c96ee78','product_name':'두부','grade':'C','cost':2602,'expires_at':now+3*3600},{'unit_id':'s1','sku':'G35745411','product_name':'시금치','grade':'C','cost':5498,'expires_at':now+48*3600},{'unit_id':'x','sku':'G35745411','product_name':'시금치','grade':'C','cost':5498,'expires_at':now+100}]
 rows,by=logic.build(units,{'G5c96ee78':{'price':2700},'G35745411':{'price':6500}},now)
 assert [r['unit'] for r in rows]==['x','t1','s1']
 assert rows[1]['남은 시간']=='3시간 0분' and rows[1]['cost']==2602
 d={x['sku']:x for x in by}
 assert d['G5c96ee78']['price_now']==1080,d
 assert d['G35745411']['price_now']==6500 and d['G35745411']['count']==2
 assert logic.left_str(-5)=='만료'
