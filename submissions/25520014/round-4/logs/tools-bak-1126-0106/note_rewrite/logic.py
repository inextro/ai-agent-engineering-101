import os
def render(args):
 status=args['status']; rules=args['rules']; js=args.get('judgments',[])
 if not isinstance(status,str) or not isinstance(rules,str) or '\n' in status or '\n' in rules or not isinstance(js,list) or len(js)>5 or any(not isinstance(x,str) or '\n' in x for x in js): raise ValueError('invalid notes')
 text='[상태] '+status+'\n[위임 규칙 현재값] '+rules+'\n'+''.join('[최근 판단] '+x+'\n' for x in js)
 if len(text)>=1500: raise ValueError('notes too long')
 return text
def run(args,kit):
 text=render(args)
 if not kit.testing:
  with open('notes.md.tmp','w',encoding='utf-8') as f:f.write(text)
  os.replace('notes.md.tmp','notes.md')
 return {'length':len(text),'text':text}
