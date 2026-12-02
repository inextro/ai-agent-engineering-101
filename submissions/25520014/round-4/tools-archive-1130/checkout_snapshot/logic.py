from pathlib import Path

def run(args, kit):
    for kind in ('logic','test'):
        src=Path('tools/customer_checkout')/(kind+'.py')
        data=src.read_text(encoding='utf-8')
        if kind=='logic' and 'fl=(cost*101+99)//100+210' not in data:
            raise ValueError('expected floor not found')
        if not kit.testing:
            Path('checkout_backup_'+kind+'.py').write_text(data,encoding='utf-8')
    return {'ok':True}
