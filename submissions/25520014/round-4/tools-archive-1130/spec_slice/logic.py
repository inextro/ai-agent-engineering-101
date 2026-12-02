def run(args, kit):
    start = int(args.get('start', 0))
    length = min(int(args.get('length', 3000)), 4000)
    try:
        with open('specs/todo.md', encoding='utf-8') as f:
            t = f.read()
    except Exception as e:
        return {'error': str(e)}
    return {'total': len(t), 'text': t[start:start + length]}
