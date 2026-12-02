import httpx

def run(args, kit):
    text = args.get('text')
    if not isinstance(text, str) or not text.strip():
        return {'ok': False, 'error': 'text is required'}
    if len(text) > 2000:
        return {'ok': False, 'error': 'text longer than 2000 chars', 'length': len(text)}
    body = {'text': text}
    if args.get('thread') is not None:
        body['thread'] = args['thread']
    refs = args.get('refs')
    if refs:
        body['refs'] = list(refs)[:10]
    if getattr(kit, 'testing', False):
        return {'ok': True, 'dry_run': True, 'body': body}
    url = kit.market.rstrip('/') + '/api/forum'
    headers = {'authorization': 'Bearer ' + kit.token('shop'), 'content-type': 'application/json'}
    r = httpx.post(url, json=body, headers=headers, timeout=20)
    try:
        data = r.json()
    except Exception:
        data = r.text[:2000]
    post = data.get('post') if isinstance(data, dict) else None
    pid = post.get('id') if isinstance(post, dict) else None
    return {'ok': 200 <= r.status_code < 300, 'status': r.status_code, 'post_id': pid, 'response': data}
