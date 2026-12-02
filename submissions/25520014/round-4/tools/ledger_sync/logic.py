import json, os, time
import httpx

def run(args, kit):
    pre = 'test_' if kit.testing else ''
    cache = pre + 'ledger_cache.jsonl'
    curf = pre + 'ledger_cursor.json'
    boardf = pre + 'board_cache.json'
    last = None
    if os.path.exists(curf):
        try:
            last = json.load(open(curf)).get('last_seq')
        except Exception:
            last = None
    if last is None:
        last = int(args.get('start_after', 0))
    seen_max = last
    stub = args.get('pages')
    max_pages = int(args.get('max_pages', 200))
    started = time.time()
    added = 0
    pages = 0
    complete = False
    client = None
    if stub is None:
        client = httpx.Client(timeout=30, headers={'authorization': 'Bearer ' + kit.token('shop')})
    with open(cache, 'a', encoding='utf-8') as f:
        while pages < max_pages and time.time() - started < 140:
            if stub is not None:
                page = stub[pages] if pages < len(stub) else []
            else:
                r = client.get(kit.market + '/api/ledger', params={'after': seen_max})
                if r.status_code != 200:
                    return {'ok': False, 'status': r.status_code, 'added': added, 'last_seq': seen_max}
                page = r.json()
                if isinstance(page, dict):
                    page = page.get('entries') or page.get('ledger') or []
            pages += 1
            new = [e for e in page if isinstance(e, dict) and isinstance(e.get('seq'), int) and e['seq'] > seen_max]
            if not new:
                complete = True
                break
            new.sort(key=lambda e: e['seq'])
            for e in new:
                if e['seq'] <= seen_max:
                    continue
                f.write(json.dumps(e, ensure_ascii=False, separators=(',', ':')) + '\n')
                seen_max = e['seq']
                added += 1
            json.dump({'last_seq': seen_max, 'ts': time.time()}, open(curf, 'w'))
    board = args.get('board')
    if board is None and client is not None:
        try:
            r = client.get(kit.market + '/api/board')
            if r.status_code == 200:
                board = r.json()
        except Exception:
            board = None
    if board is not None:
        json.dump(board, open(boardf, 'w'), ensure_ascii=False)
    return {'ok': True, 'added': added, 'last_seq': seen_max, 'pages': pages, 'complete': complete, 'board_saved': board is not None}
