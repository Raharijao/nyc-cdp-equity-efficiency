import sys
sys.path.insert(0,'work/python_packages');import pandas as pd
p=pd.read_csv('outputs/focused_reachability_review_2026-10-19/tables/directed_arc_restriction_adjudication.csv');print(p[p.original_review_group&p.derived_state.eq('AMBIGUOUS_HOLD')].to_string(index=False))
