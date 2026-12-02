import re

def test(run, kit):
    try:
        perm = open('permission.yml', encoding='utf8').read()
    except Exception:
        perm = None
    names = set()
    for fn in ('logic.py', 'checkout_backup_logic.py'):
        try:
            src = open(fn, encoding='utf8').read()
        except Exception:
            continue
        for m in re.finditer(r"open\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"][wa]", src):
            names.add(m.group(1))
        for m in re.finditer(r"Path\(\s*['\"]([^'\"]+)['\"]\s*\)\.write_text", src):
            names.add(m.group(1))
    if perm is not None:
        for n in sorted(names):
            assert n in perm, 'not in permission.yml write list: ' + n
        for need in ('missing_requests.jsonl', 'checkout_reservations.json', 'last_options.json', 'checkout_log.jsonl'):
            assert need in perm, 'missing from permission.yml: ' + need
    return True
