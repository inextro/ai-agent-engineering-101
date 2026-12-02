def test(run,kit):
 r=run({'status':'정상','rules':'시험 0.5','judgments':['관찰']},kit)
 assert r['text']=='[상태] 정상\n[위임 규칙 현재값] 시험 0.5\n[최근 판단] 관찰\n'
 try: run({'status':'x\ny','rules':'z'},kit); assert False
 except ValueError: pass
 try: run({'status':'x'*1500,'rules':'z'},kit); assert False
 except ValueError: pass
