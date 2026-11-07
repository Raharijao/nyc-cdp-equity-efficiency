from pathlib import Path
p=Path(__file__).parent/'integration_diagnostics.py'
s=p.read_text(encoding='utf-8').replace("'review_decision':'DEFER'","'review_decision':'PENDING'").replace('Pending human inspection; DEFER is not rejection','No human decision recorded; choose ACCEPT, REJECT, or DEFER').replace("rm.review_decision.eq('DEFER').all()","rm.review_decision.eq('PENDING').all()")
p.write_text(s,encoding='utf-8')
