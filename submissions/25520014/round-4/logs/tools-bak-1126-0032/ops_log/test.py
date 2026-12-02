def test(run,kit):
 assert run({'text':'[수정] 시험'},kit)['logged']
 try:run({'text':'a\nb'},kit);assert False
 except ValueError:pass
