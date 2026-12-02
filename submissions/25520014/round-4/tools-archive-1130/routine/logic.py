import httpx

def run(args, kit):
    alerts=[]
    if getattr(kit,'testing',False):
        w={'open':False,'seconds_to_open':60,'max_sleep':75,'opens_at_kst':'test','opens_at':1}
    else:
        try:
            h={'authorization':'Bearer '+kit.token('shop')}
            r=httpx.get(kit.market+'/api/restock',headers=h,timeout=20)
            w=r.json() if r.status_code==200 else {}
            if r.status_code!=200: alerts.append('next_window HTTP '+str(r.status_code))
        except Exception as e:
            w={}; alerts.append('next_window: '+str(e)[:200])
    alerts.append('운영 하위 도구는 이 호출에서 실행되지 않음; 별도 도구 호출 필요')
    return {'alerts':alerts,'sales':None,'forum':{'posted':False,'wait':None},'window':{'open':w.get('open'),'opens_at':w.get('opens_at'),'opens_at_kst':w.get('opens_at_kst'),'opens_in':w.get('seconds_to_open')},'max_sleep':w.get('max_sleep',0)}
