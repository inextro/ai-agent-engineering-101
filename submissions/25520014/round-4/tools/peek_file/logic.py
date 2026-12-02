def run(args, kit):
    p = str(args.get('path', ''))
    if p.startswith('/') or '..' in p:
        return {'error': 'bad_path'}
    n = int(args.get('n', 5)); mc = int(args.get('max_chars', 3000))
    try:
        with open(p, encoding='utf-8') as f:
            lines = f.read().splitlines()
    except Exception as ex:
        return {'error': str(ex)[:150]}
    return {'lines_total': len(lines), 'tail': '\n'.join(lines[-n:])[-mc:]}
