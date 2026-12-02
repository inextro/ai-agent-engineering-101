import httpx, json

def run(args, kit):
    path = str(args.get('path') or '/api/restock')
    url = path if path.startswith('http') else kit.market.rstrip('/') + '/' + path.lstrip('/')
    if not url.startswith(kit.market.rstrip('/')):
        return {'error': 'only market host allowed'}
    mx = int(args.get('max_chars') or 12000)
    h = {}
    try:
        h['authorization'] = 'Bearer ' + kit.token('shop')
    except Exception:
        pass
    r = httpx.get(url, headers=h, timeout=30, follow_redirects=True)
    try:
        body = r.json()
        s = json.dumps(body, ensure_ascii=False)
        if len(s) > mx:
            return {'status': r.status_code, 'url': url, 'truncated': True, 'text': s[:mx]}
        return {'status': r.status_code, 'url': url, 'body': body}
    except Exception:
        return {'status': r.status_code, 'url': url, 'text': r.text[:mx]}
