import sys
sys.path.insert(0,'work/python_packages')
import pandas as pd
x=pd.read_csv('outputs/approach_a_spatial_qa_2026-10-19/tables/origin_connectivity_QA_SUPERSET_ALL_TRACTS.csv')
x=x[x.method.eq('largest_component_point_on_surface')];n=x[~x.has_any_QA_superset_access_in_component];p=n[n.E_TOTPOP.gt(0)]
print('No proxy in component',len(n),'positive',len(p),'population',p.E_TOTPOP.sum(),'positive valid rank',len(p[p.RPL_THEMES.between(0,1)]))
print('Node footprint coverage:',pd.read_csv('outputs/approach_a_spatial_qa_2026-10-19/tables/graph_borough_coverage.csv').to_string(index=False))
