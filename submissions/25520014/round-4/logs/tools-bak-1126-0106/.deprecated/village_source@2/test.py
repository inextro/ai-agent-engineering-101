def test(run,kit):
 try:run({'path':'../bad.py'},kit);assert False
 except ValueError:pass
