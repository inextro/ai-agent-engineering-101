from pathlib import Path
import math
_source=Path('checkout_backup_logic.py').read_text(encoding='utf-8')
exec(compile(_source,'checkout_backup_logic.py','exec'),globals())
_original_run=run
def unit_price(u,base,now):
    cost=int(u['cost'])
    if cost<0: raise ValueError('cost')
    if str(u.get('kind','')).lower()=='goods':
        supplied=int(u.get('supplied_at') or now)
        elapsed=max(0,now-supplied)
        storage=math.ceil(cost*0.005*elapsed/3600)
        floor=(cost*101+99)//100+210+storage
        if not base or base<=0: base=(cost*125+99)//100
        return max(int(base),floor),''
    if str(u.get('kind','')).lower() not in ('food',''): raise ValueError('unknown kind')
    if not base or base<=0: base=(cost*125+99)//100
    raw=int(base); left=expof(u)-now
    if left<4*3600:return max(raw*4//10,raw//100+211),'유통기한 4시간 이내 할인'
    floor=(cost*105+99)//100+210
    adjusted=max(raw,floor)
    if left<12*3600:return max(adjusted*7//10,floor),'유통기한 12시간 이내 할인 (원가 하한 적용)'
    return adjusted,''
def run(args,kit):
    return _original_run(args,kit)
