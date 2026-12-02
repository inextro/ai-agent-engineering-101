import re
from pathlib import Path

def run(args, kit):
    name = args.get('tool', '')
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9_]+', name):
        return {'error': 'invalid tool'}
    start = args.get('start', 0)
    length = args.get('length', 4000)
    if not isinstance(start, int) or not isinstance(length, int) or start < 0 or not 0 <= length <= 4000:
        return {'error': 'invalid range'}
    try:
        text = Path('tools', name, 'logic.py').read_text(encoding='utf-8')
    except OSError as e:
        return {'error': str(e)}
    return {'tool': name, 'start': start, 'length': len(text), 'content': text[start:start+length]}
