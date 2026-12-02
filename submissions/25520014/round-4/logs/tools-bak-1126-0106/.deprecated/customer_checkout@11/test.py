import logic
def test(run,kit):
 units=[{'unit_id':'tofu','sku':'G5c96ee78','product_name':'실큰두부','expires_at':200},{'unit_id':'greens','sku':'G159be1f8','product_name':'취나물','expires_at':100},{'unit_id':'water','sku':'G00b8acf0','product_name':'생수','expires_at':300},{'unit_id':'egg','sku':'Gab7c8b3d','product_name':'계란','expires_at':400}]
 assert logic.pick('두부 있어요?',units,{})[0]['unit_id']=='tofu'
 assert logic.pick('취나물 주세요',units,{})[0]['unit_id']=='greens'
 assert logic.pick('물 있나요',units,{})[0]['unit_id']=='water'
 assert logic.pick('계란 있어요?',units,{})[0]['unit_id']=='egg'
 now=1000000
 tofu={'cost':2602,'expires_at':now+3*3600,'sku':'G5c96ee78'}
 p,w=logic.unit_price(tofu,2700,now);assert p==1080,p
 u={'cost':2000,'expires_at':now+3*3600}
 p,w=logic.unit_price(u,4000,now);assert p==1600,p
 p,w=logic.unit_price({'cost':50,'expires_at':now+3600},100,now);assert p==214,p
 assert logic.fee_floor(1080)==1080 and logic.fee_floor(0)==214
 u={'cost':2000,'expires_at':now+8*3600}
 p,w=logic.unit_price(u,4000,now);assert p==2800,p
 tofu8={'cost':2602,'expires_at':now+8*3600}
 p,w=logic.unit_price(tofu8,2700,now);assert p==2839,p
 u={'cost':2000,'expires_at':now+48*3600}
 p,w=logic.unit_price(u,4000,now);assert p==4000 and w==''
 p,w=logic.unit_price(u,1000,now);assert p==2230
 p,w=logic.unit_price(u,0,now);assert p==2500
 assert logic.pick('두부',[{'unit_id':'old','sku':'G5c96ee78','product_name':'두부','expires_at':now+10}],{},now)==[]
