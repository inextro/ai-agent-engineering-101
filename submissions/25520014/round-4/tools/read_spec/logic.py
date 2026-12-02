import os

def run(args, kit):
    p = 'specs/todo.md'
    if not os.path.exists(p):
        return {'exists': False, 'text': ''}
    return {'exists': True, 'text': open(p, encoding='utf-8').read()}
