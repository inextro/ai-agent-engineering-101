import math

def components(n,category_rate,segments,ours,market,sellers):
 if n<0 or category_rate<0 or ours<0 or market<0 or ours>market or sellers<0: raise ValueError('invalid counts')
 if market==0 and sellers==0: raise ValueError('no seller count for fallback')
 r=(n+3*category_rate)/9
 exposure=0.0
 for segment in segments:
  m=float(segment['m']); seconds=float(segment['seconds'])
  if m<0 or seconds<0: raise ValueError('invalid segment')
  exposure+=m*seconds/3600
 share=ours/market if market and ours else 0.5/sellers if sellers else None
 if share is None: raise ValueError('no seller count for fallback')
 lam=r*exposure
 return {'smoothed_rate_per_village_day':r,'exposure_village_days':exposure,'market_lambda':lam,'share':share,'mu':lam*share}

def run(args,kit):
 if args.get('mode')!='components': return {'complete':False,'blocked':'7·8단계 명세 및 데이터 통합 미완료; 입고 금지'}
 result=components(float(args['n']),float(args['category_rate']),args['multipliers'],int(args['ours']),int(args['market']),int(args['sellers']))
 return {'complete':False,'components':result,'blocked':'전체 예측 및 입고 권고 미구현'}
