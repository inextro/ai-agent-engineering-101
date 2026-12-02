import os,datetime
def run(args,kit):
 text=args['text']
 if not isinstance(text,str) or not text.strip() or '\n' in text:raise ValueError('one nonempty line required')
 os.makedirs('logs',exist_ok=True)
 if not kit.testing:
  with open('logs/ops.log','a',encoding='utf8') as f:f.write(datetime.datetime.now(datetime.timezone.utc).isoformat()+' '+text+'\n')
 return {'logged':True}
