import sys
sys.path.insert(0,'work/python_packages')
import pandas as pd
x=pd.read_csv('outputs/approach_a_spatial_qa_2026-10-19/tables/origin_comparison_ALL_TRACTS_PROVISIONAL.csv',dtype={'GEOID':str})
print(x.groupby('method').agg(tracts=('GEOID','size'),outside=('origin_outside_polygon','sum'),snap100=('snap_over_100m','sum'),snap250=('snap_over_250m','sum'),snap_max_m=('snap_m','max'),components=('network_component','nunique'),shift250=('displacement_over_250m','sum')).to_string())
