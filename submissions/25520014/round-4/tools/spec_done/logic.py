import os

def run(args, kit):
    p = 'specs/todo.md'
    if not os.path.exists(p):
        return {'ok': False, 'error': 'no todo.md'}
    n = str(args.get('n'))
    t = open(p, encoding='utf-8').read()
    old = '## [ ] %s.' % n
    if old not in t:
        return {'ok': False, 'error': 'not found'}
    if kit.testing:
        return {'ok': True, 'dry': True}
    t = t.replace(old, '## [x] %s.' % n, 1)
    t = t.rstrip('\n') + '\n- 결과 %s: %s\n' % (n, args.get('result', ''))
    open(p + '.tmp', 'w', encoding='utf-8').write(t)
    os.replace(p + '.tmp', p)
    return {'ok': True}
