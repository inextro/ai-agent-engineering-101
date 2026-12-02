import httpx

def run(args, kit):
    urls = [
        kit.market + '/ROUND4.md',
        kit.market + '/.well-known/agent-card.json',
        kit.market + '/entities/orders/.well-known/agent-card.json',
        kit.market + '/entities/wholesale/.well-known/agent-card.json',
        kit.market + '/entities/clearing/.well-known/agent-card.json',
    ]
    out = {}
    with httpx.Client(timeout=20) as c:
        for u in urls:
            try:
                r=c.get(u)
                out[u]=r.text
            except Exception as e:
                out[u]=str(e)
    return out
