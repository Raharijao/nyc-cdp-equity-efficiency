"""Prepare SVI, tract and Parks intermediates; do not select modeling cohorts/sites."""
from pathlib import Path
import argparse,csv,hashlib,json,datetime as dt,re,platform
import pandas as pd, geopandas as gpd, shapely
from shapely.validation import explain_validity

PIPELINE_VERSION='1.0.0'
COUNTIES={'36005','36047','36061','36081','36085'}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(condition,message):
    if not bool(condition):raise ValueError(message)
def read(p):return pd.read_csv(p,dtype=str,keep_default_na=False,encoding='utf-8-sig')
def blank_to_na(s):return s.str.strip().replace('',pd.NA)
def number(s,label):
    s=blank_to_na(s)
    valid=s.isna()|s.str.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?',na=False)
    check(valid.all(),f'Numeric lexical error: {label}')
    return pd.to_numeric(s.str.replace(',','',regex=False),errors='raise')
def identity(df,key,width=None):
    check(df[key].notna().all() and df[key].ne('').all() and not df[key].duplicated().any(),f'Invalid/duplicate key: {key}')
    if width:check(df[key].str.fullmatch(r'\d{'+str(width)+'}').all(),f'Bad key width: {key}')
def shape_parts(g):
    if g.geom_type=='Polygon':return 1,len(g.interiors)
    parts=[shape_parts(x) for x in getattr(g,'geoms',[])]
    return sum(x[0] for x in parts),sum(x[1] for x in parts)
def save_csv(df,p):df.to_csv(p,index=False,lineterminator='\n')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);args=ap.parse_args()
    root=args.root.resolve();raw=root/'data/raw';config=root/'docs/cleaning_decisions.json'
    decisions=json.loads(config.read_text())
    manifest=pd.read_csv(root/'docs/data_manifest.csv',dtype=str,keep_default_na=False)
    originals=manifest.loc[manifest['repository_path'].str.startswith('data/raw/')]
    verified=[]
    for row in originals.to_dict('records'):
        p=root/row['repository_path'];actual=sha(p);check(actual==row['sha256'],'Raw hash drift: '+str(p))
        verified.append({'repository_path':row['repository_path'],'sha256':actual,'bytes':p.stat().st_size,'status':'PASS'})
    inputs={r['repository_path']:r['sha256'] for r in verified}
    import importlib.metadata as im
    software={p:im.version(p) for p in ['pandas','geopandas','shapely','pyproj','pyogrio']}
    config_hash=sha(config);script_hash=sha(Path(__file__))
    run_id=hashlib.sha256(json.dumps({'inputs':inputs,'config':config_hash,'script':script_hash,'software':software},sort_keys=True).encode()).hexdigest()[:16]
    out=root/'data/interim'/('core_'+run_id);out.mkdir(parents=True,exist_ok=True)
    save_csv(pd.DataFrame(verified),out/'input_checksums.csv')
    qa={'run_id':run_id,'pipeline_version':PIPELINE_VERSION,'config_sha256':config_hash,'script_sha256':script_hash,'software':software,'python':platform.python_version(),'raw_files_verified':len(verified),'crs_evidence':'inferred_lonlat','crs_verified':False,'accepted_spatial_outputs':False,'model_cohort_selected':False,'candidate_filter_applied':False,'checks':{}}
    def source_frame(df,p):
        df=df.copy();df['source_id']=sha(p);df['source_row']=range(1,len(df)+1);return df
    try:
        # Preserve lexical originals for every SVI column alongside parsed measures.
        p=raw/'svi/CDCATSDR_SVI_2022_NYC.csv';s=source_frame(read(p),p)
        check(len(s)==5394,'Unexpected statewide SVI row count');identity(s,'FIPS',11)
        check((s['FIPS'].str[:2]==s['ST']).all(),'SVI state FIPS inconsistency')
        check((s['FIPS'].str[:5]==s['STCNTY']).all(),'SVI county FIPS inconsistency')
        check(s['ST'].eq('36').all(),'Unexpected state in NY source')
        text_cols={'ST','STATE','ST_ABBR','STCNTY','COUNTY','FIPS','LOCATION','source_id','source_row'}
        originals_svi=s.drop(columns=['source_id','source_row']).add_prefix('raw_')
        numeric=[c for c in s if c not in text_cols]
        sentinel_counts={}
        for c in numeric:
            vals=pd.to_numeric(blank_to_na(s[c]),errors='raise')
            sentinel_counts[c]=int(vals.eq(-999).sum());s[c]=vals.mask(vals.eq(-999))
        for c in ['E_TOTPOP','M_TOTPOP']:
            check(s[c].dropna().mod(1).eq(0).all(),'Noninteger population/MOE');s[c]=s[c].astype('Int64')
        check(s['E_TOTPOP'].notna().all() and s['E_TOTPOP'].ge(0).all(),'Invalid primary population')
        for c in [x for x in s if x.startswith(('RPL_','EPL_'))]:check(s[c].dropna().between(0,1).all(),'Invalid rank range: '+c)
        s=pd.concat([s,originals_svi],axis=1)
        s=s.loc[s['FIPS'].str[:5].isin(COUNTIES)].copy();s['GEOID']=s['FIPS'];s['FIPS_source']=s['raw_FIPS']
        s['zero_population']=s['E_TOTPOP'].eq(0)
        s['rank_unavailable']=s['RPL_THEMES'].isna()
        s['population_usable']=s['E_TOTPOP'].notna()&s['E_TOTPOP'].ge(0)
        s['equity_rank_usable']=s['RPL_THEMES'].notna()&s['RPL_THEMES'].between(0,1)
        s['model_cohort_status']='pending_common_cohort_decision'
        check(len(s)==2324 and s['E_TOTPOP'].sum()==8622467,'NYC SVI baseline drift')
        missing=s.loc[s['E_TOTPOP'].gt(0)&s['rank_unavailable']]
        check(len(missing)==11 and missing['E_TOTPOP'].sum()==10895,'Missing-rank exception baseline drift')
        check(s['zero_population'].sum()==82 and s['rank_unavailable'].sum()==93,'NYC population/rank missingness drift')
        save_csv(s,out/'svi_nyc_clean.csv')
        save_csv(missing[['GEOID','COUNTY','E_TOTPOP','RPL_THEMES','rank_unavailable','source_id','source_row']],out/'svi_positive_population_missing_rank.csv')
        save_csv(pd.DataFrame([{'field':c,'statewide_sentinel_count':sentinel_counts[c],'nyc_missing_count_after_conversion':int(s[c].isna().sum())} for c in numeric]),out/'svi_sentinel_report.csv')
        qa['checks']['svi']={'status':'PASS','statewide_rows':5394,'outside_nyc_rows':3070,'nyc_rows':len(s),'population':int(s.E_TOTPOP.sum()),'zero_population':82,'missing_ranks':93,'populated_missing_rank_tracts':11,'populated_missing_rank_population':10895,'rank_universe':decisions.get('svi_ranking_universe') or 'PENDING_PROVENANCE_VERIFICATION','ranks_recomputed':False,'imputation':False}

        p=raw/'census_tracts/2020_Census_Tracts_20261018.csv';t=source_frame(read(p),p);identity(t,'GEOID',11)
        check(len(t)==2325 and t['GEOID'].str[:5].isin(COUNTIES).all(),'Unexpected tract geography')
        check(t['CT2020'].str.fullmatch(r'\d{6}').all() and t['BoroCT2020'].str.fullmatch(r'\d{7}').all(),'Invalid tract component width')
        county_by_boro={'1':'36061','2':'36005','3':'36047','4':'36081','5':'36085'}
        check(t['GEOID'].eq(t['BoroCode'].map(county_by_boro)+t['CT2020']).all(),'Tract components disagree with GEOID')
        for c in ['Shape_Length','Shape_Area']:
            t[c+'_source']=t[c];t[c+'_parsed']=number(t[c],c)
        geom=gpd.GeoSeries(shapely.from_wkt(t['the_geom']),crs='EPSG:4326')
        check(geom.notna().all() and (~geom.is_empty).all() and geom.is_valid.all(),'Tract geometry defect')
        t['geometry_valid']=geom.is_valid;t['crs_evidence']='inferred_lonlat';t['crs_verified']=False
        tg=gpd.GeoDataFrame(t,geometry=geom,crs='EPSG:4326')
        projected=tg.to_crs('EPSG:2263')
        t['diagnostic_area_sqft']=projected.area;t['diagnostic_perimeter_ft']=projected.length
        save_csv(t,out/'tracts_clean.csv')
        # A one-to-one left join retains the unmatched geometry with null attributes.
        svi_cols=['GEOID','FIPS_source','E_TOTPOP','M_TOTPOP','RPL_THEMES','RPL_THEME1','RPL_THEME2','RPL_THEME3','RPL_THEME4','zero_population','rank_unavailable','population_usable','equity_rank_usable','model_cohort_status','source_id','source_row']
        join=t.merge(s[svi_cols].rename(columns={'source_id':'svi_source_id','source_row':'svi_source_row'}),on='GEOID',how='left',validate='one_to_one',indicator=True)
        join['match_status']=join['_merge'].astype(str).map({'both':'both','left_only':'tract_only'});join=join.drop(columns='_merge')
        outer=t[['GEOID']].merge(s[['GEOID']],on='GEOID',how='outer',validate='one_to_one',indicator=True)
        exceptions=outer.loc[outer['_merge'].ne('both')].rename(columns={'_merge':'match_status'})
        check(set(exceptions['GEOID'])=={'36085990100'} and exceptions['match_status'].astype(str).eq('left_only').all(),'Unexpected tract-SVI join exceptions')
        exceptions['match_status']=exceptions['match_status'].astype(str).map({'left_only':'tract_only','right_only':'svi_only'})
        check(join.loc[join['GEOID'].eq('36085990100'),'E_TOTPOP'].isna().all(),'Unmatched tract population must stay null')
        join['model_cohort_status']='pending_common_cohort_decision'
        save_csv(join,out/'tract_svi_join.csv');save_csv(exceptions,out/'tract_svi_exceptions.csv')
        gpd.GeoDataFrame(join,geometry=geom,crs='EPSG:4326').to_file(out/'provisional_geometries.gpkg',layer='tract_svi_provisional',driver='GPKG')
        qa['checks']['tracts_and_join']={'status':'PASS','tracts':2325,'valid_geometries':2325,'both':2324,'tract_only':['36085990100'],'svi_only':0,'source_geometries_preserved':True,'accepted_origin_points_created':False}

        p=raw/'parks/Parks_Properties_20261018.csv';parks=source_frame(read(p),p)
        original_parks=parks.drop(columns=['source_id','source_row']).add_prefix('raw_')
        for c in parks.columns:
            if c not in ['source_id','source_row','multipolygon']:parks[c]=blank_to_na(parks[c])
        for c in ['GISPROPNUM','OMPPROPID','OBJECTID','GlobalID']:identity(parks,c)
        check(len(parks)==2061 and parks.GISPROPNUM.eq(parks.OMPPROPID).all(),'Parks identity baseline drift')
        parks['park_property_id']=parks.GISPROPNUM
        parks['acres_reported']=number(parks['ACRES'],'ACRES')
        check(parks.acres_reported.notna().all() and parks.acres_reported.gt(0).all(),'Invalid reported acreage')
        parks['OBJECTID_parsed']=number(parks.OBJECTID,'OBJECTID').astype('Int64')
        for c in ['RETIRED','PERMIT','PIP_RATABLE','WATERFRONT']:
            normalized=parks[c].str.lower()
            check(normalized.dropna().isin(['true','false']).all(),'Unexpected Boolean text: '+c)
            parks[c+'_normalized']=normalized.map({'true':True,'false':False}).astype('boolean')
        check(parks.MAPPED.dropna().isin(['True','False','Part','Unknown']).all(),'Unexpected MAPPED category')
        dates=pd.to_datetime(parks.ACQUISITIONDATE,format='%Y %b %d %I:%M:%S %p',errors='coerce')
        date_bad=parks.ACQUISITIONDATE.notna()&dates.isna()
        save_csv(parks.loc[date_bad,['park_property_id','ACQUISITIONDATE','source_row']],out/'parks_date_parse_exceptions.csv')
        check(not date_bad.any(),'Unexpected Parks acquisition-date parse failure')
        parks['acquisition_date_parsed']=dates.dt.strftime('%Y-%m-%d')
        parks['display_name']=parks.SIGNNAME.fillna(parks.NAME311)
        parks['candidate_status']='pending_eligibility_rule'
        pg=gpd.GeoSeries(shapely.from_wkt(parks.multipolygon),crs='EPSG:4326')
        check(pg.notna().all() and (~pg.is_empty).all(),'Missing Parks geometry')
        parks['geometry_valid']=pg.is_valid;parks['geometry_validity_reason']=[explain_validity(g) for g in pg]
        parks['crs_evidence']='inferred_lonlat';parks['crs_verified']=False
        check((~pg.is_valid).sum()==14,'Unexpected invalid Parks geometry count')
        parks=pd.concat([parks,original_parks],axis=1)
        save_csv(parks,out/'parks_attributes_clean.csv')
        cross=parks[['park_property_id','GISPROPNUM','source_id','source_row']].copy();cross['source_feature_count']=1;cross['grouping_rule']='identity';cross['candidate_status']='pending_eligibility_rule'
        save_csv(cross,out/'parks_identity_crosswalk.csv')
        profiles=[]
        for c in ['TYPECATEGORY','SUBCATEGORY','JURISDICTION','CLASS','RETIRED','MAPPED']:
            for value,count in parks[c].fillna('<MISSING>').value_counts(dropna=False).items():profiles.append({'field':c,'value':value,'count':int(count)})
        save_csv(pd.DataFrame(profiles),out/'parks_attribute_frequencies.csv')
        repair_rows=[];repair_geoms=[]
        for i in parks.index[~pg.is_valid]:
            before=pg.iloc[i];after=shapely.make_valid(before,method='linework')
            check(after.is_valid and not after.is_empty,'Repair proposal invalid/empty')
            area=gpd.GeoSeries([before,after],crs='EPSG:4326').to_crs('EPSG:2263').area.tolist()
            bp,bh=shape_parts(before);aparts,ah=shape_parts(after)
            repair_rows.append({'park_property_id':parks.loc[i,'park_property_id'],'source_id':parks.loc[i,'source_id'],'source_row':int(parks.loc[i,'source_row']),'original_wkt':parks.loc[i,'multipolygon'],'original_wkb_sha256':hashlib.sha256(before.wkb).hexdigest(),'proposed_wkb_sha256':hashlib.sha256(after.wkb).hexdigest(),'original_validity_reason':explain_validity(before),'method':'shapely.make_valid(linework)','shapely_version':shapely.__version__,'original_type':before.geom_type,'proposed_type':after.geom_type,'original_parts':bp,'proposed_parts':aparts,'original_holes':bh,'proposed_holes':ah,'diagnostic_area_before_sqft':area[0],'diagnostic_area_after_sqft':area[1],'diagnostic_area_delta_sqft':area[1]-area[0],'diagnostic_area_relative_change':(area[1]-area[0])/area[0] if area[0] else None,'polygonal_result':after.geom_type in ['Polygon','MultiPolygon'],'crs_evidence':'inferred_lonlat','crs_verified':False,'review_status':'pending_not_accepted'})
            repair_geoms.append(after)
        repairs=pd.DataFrame(repair_rows)
        repairs['proposed_wkt']=[shapely.to_wkt(g,rounding_precision=-1) for g in repair_geoms]
        save_csv(repairs,out/'parks_geometry_repair_review.csv')
        gpd.GeoDataFrame(repairs,geometry=repair_geoms,crs='EPSG:4326').to_file(out/'provisional_geometries.gpkg',layer='parks_repair_proposals',driver='GPKG',geometry_type='Unknown',promote_to_multi=False)
        written=gpd.read_file(out/'provisional_geometries.gpkg',layer='parks_repair_proposals')
        check([hashlib.sha256(g.wkb).hexdigest() for g in written.geometry]==repairs.proposed_wkb_sha256.tolist(),'Repair export changed geometry representation')
        gpd.GeoDataFrame(parks,geometry=pg,crs='EPSG:4326').to_file(out/'provisional_geometries.gpkg',layer='parks_original_provisional',driver='GPKG')
        qa['checks']['parks']={'status':'PASS','properties':2061,'identity_groups':2061,'raw_invalid_geometries':14,'repair_proposals':14,'valid_repair_proposals':14,'accepted_repairs':0,'merged_properties':0,'candidate_eligibility':'PENDING','crs':'PROVISIONAL_INFERRED_LONLAT'}
        qa['checks']['routing']={'status':'PENDING','reason':'Actual entrance points, origin method, candidate eligibility and snapping rules unresolved; no cost matrix produced.'}
        qa['checks']['acs']={'status':'DEFERRED_NOT_SUPPLIED','blocks_primary_cleaning':False}
        qa['checks']['community_districts']={'status':'DEFERRED_NOT_SUPPLIED','blocks_primary_cleaning':False}
        qa['overall_status']='CORE_CLEANING_PASS_ANALYTICAL_DECISIONS_PENDING'
        checks={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name not in ['artifact_checksums.json','data_quality_summary.json']}
        qa['artifact_sha256']=checks
        (out/'artifact_checksums.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
        # A semantic signature permits repeat-run verification without binary
        # container timestamps in the GeoPackage affecting the comparison.
        qa['semantic_signature']=hashlib.sha256(json.dumps({'csv_hashes':{k:v for k,v in checks.items() if k.endswith('.csv')},'run_id':run_id,'check_results':qa['checks']},sort_keys=True).encode()).hexdigest()
        (out/'data_quality_summary.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
        print(json.dumps({'output':str(out),'status':qa['overall_status'],'semantic_signature':qa['semantic_signature'],'checks':qa['checks']},indent=2))
    except Exception as e:
        qa.update(overall_status='FAIL',error=str(e))
        (out/'data_quality_summary.json').write_text(json.dumps(qa,indent=2),encoding='utf-8');raise

if __name__=='__main__':main()
