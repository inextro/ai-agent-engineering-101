def run(args, kit):
 import re
 from pathlib import Path
 s=Path('specs/todo.md').read_text()
 return {'pending':re.findall(r'^## \[ \].*?(?=^## |\Z)',s,re.M|re.S)}