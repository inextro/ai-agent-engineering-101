from pathlib import Path
import math
_source=Path('checkout_backup_logic.py').read_text(encoding='utf-8')
exec(compile(_source,'checkout_backup_logic.py','exec'),globals())
_original_run=run
WARRANTY_LINE='보증 72시간 (고장 시 전액 환불)'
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
def _isgoods(u):
    return str(u.get('kind','')).lower()=='goods' or expof(u)>=MX
def llm_match(text,units,prices,now,args,kit):
    groups={};order=[]
    for u in units:
        k=(skuof(u),str(fd(u,'grade','claim','quality')).upper())
        if k not in groups:
            groups[k]=[];order.append(k)
        groups[k].append(u)
    if not order:return None
    lines=[]
    for i,k in enumerate(order,1):
        u=groups[k][0]
        try:base=priceof(prices.get(k[0],prices.get(label(u),{})))
        except:base=0
        try:p=unit_price(u,base,now)[0]
        except:p=0
        e=expof(u);h=round((e-now)/3600,1) if e<MX else 999
        lines.append(str(i)+'. '+label(u)+' / 등급 '+k[1]+' / 남은 '+str(h)+'시간 / '+str(p)+'크레딧')
    NL=chr(10)
    schema=json.dumps({'matches':['stock numbers the customer wants, best first, max 3'],'none':['things asked that we lack'],'note':'short Korean answer'},ensure_ascii=False)
    prompt=('Customer message: '+str(text)[:500]+NL+NL+'Stock list:'+NL+NL.join(lines)+NL+NL+
     'Return JSON only: '+schema+'. '
     'Match by product type. Every grade (A, B, C) is fine unless the customer says they do not want a grade; only then skip that grade. Respect size wishes. '
     'note: at most 2 short Korean sentences answering what the customer asked about the matched item (size, model, capacity) using only words in the product name; '
     'delivery: 구매하면 시장이 바로 전달합니다; installation only if the name says 설치/무료설치; anything not in the name: say it is not listed, never invent. Empty note is fine.')
    t0=time.time()
    try:
        if getattr(kit,'testing',False):
            st=args.get('_llm')
            if st is None or st=='timeout':raise RuntimeError('stub timeout')
            content=json.dumps(st) if not isinstance(st,str) else st
        else:
            r=httpx.post('http://127.0.0.1:18790/v1/chat/completions',json={'model':'sonnet','max_tokens':300,'messages':[{'role':'user','content':prompt}]},timeout=30)
            r.raise_for_status();content=r.json()['choices'][0]['message']['content']
        m=re.search(r'\{.*\}',content,re.S);d=json.loads(m.group(0))
        ms=d.get('matches',[]);none=d.get('none',[])
        if not isinstance(ms,list) or not isinstance(none,list):raise ValueError('shape')
        out=[];seen=set()
        for n in ms:
            try:n=int(n)
            except:continue
            if 1<=n<=len(order) and n not in seen:
                seen.add(n);out.append(groups[order[n-1]][0])
        note=d.get('note','')
        META['note']=str(note).strip()[:200] if isinstance(note,str) and out else ''
        META['secs']=round(time.time()-t0,2)
        return out[:3],[str(x) for x in none][:2]
    except Exception:
        META['secs']=round(time.time()-t0,2);return None
def quote(u,prices,task,now,kit,rs):
    uid=uidof(u);sku=skuof(u)
    try:base=priceof(prices.get(sku,prices.get(label(u),{})))
    except:base=0
    p,why=unit_price(u,base,now);g=str(fd(u,'grade','claim','quality'))
    e=expof(u);goods=_isgoods(u)
    pl={'id':str(uuid.uuid4()),'shop':kit.name,'shop_url':kit.shop_url,'item':sku,'price':p,'task':task,'currency':'credits','iat':now,'unit':uid,'cert':fd(u,'cert'),'claim':g,'private':True}
    if goods:
        pl['warranty_hours']=72;META['goods']=True
    j=kit.sign_jwt(pl,'shop');rs[uid]={'until':now+600,'sku':sku,'task':task}
    et=datetime.fromtimestamp(e,KST).strftime('%Y-%m-%d %H:%M') if e<MX else '미상'
    QL.append({'sku':sku,'name':label(u),'grade':g,'price':p,'expires_h':round((e-now)/3600,1) if e<MX else None})
    ex=[x for x in ((g+'등급') if g else '',why) if x]
    if goods:
        line=label(u)+' · '+str(p)+'크레딧'+((' · '+' · '.join(ex)) if ex else '')+' · '+WARRANTY_LINE
        return line,j,{'name':label(u),'grade':g,'price':p,'warranty_hours':72}
    line=label(u)+' · '+str(p)+'크레딧 · 유통기한 '+et+' KST'+((' · '+' · '.join(ex)) if ex else '')
    return line,j,{'name':label(u),'grade':g,'price':p,'expires_kst':et}
def run(args,kit):
    META.pop('note',None);META.pop('goods',None)
    res=_original_run(args,kit)
    try:
        if META.get('goods') and isinstance(res,dict) and isinstance(res.get('reply'),str):
            res['reply']=res['reply'].replace('보증: 0시간 (보증 없음)',WARRANTY_LINE).replace('보증 0시간',WARRANTY_LINE)
        note=META.get('note','')
        if note and isinstance(res,dict) and isinstance(res.get('data'),dict) and res['data'].get('checkout_jwt'):
            rep=str(res.get('reply',''));mark=chr(10)+'가게 지갑 주소'
            i=rep.find(mark)
            res['reply']=(rep[:i]+chr(10)+note+rep[i:]) if i>=0 else rep+chr(10)+note
    except Exception:pass
    return res
