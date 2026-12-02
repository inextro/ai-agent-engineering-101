def test(run,kit):
 from datetime import datetime,timezone
 e=int(datetime(2026,11,25,11,30,tzinfo=timezone.utc).timestamp())
 assert run.__globals__['format_expiry'](e)=='2026-11-25 20:30 KST'
 assert callable(run)
