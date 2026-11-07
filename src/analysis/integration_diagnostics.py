"""Draft integration diagnostics only: no eligibility approval, matrix or optimization."""
from pathlib import Path
import argparse,csv,hashlib,json,math,re,sqlite3,datetime as dt
import numpy as np,pandas as pd,geopandas as gpd,shapely
from shapely.ops import transform
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

BORO={'B':'Brooklyn','M':'Manhattan','Q':'Queens','R':'Staten Island','X':'Bronx'}
COLORS={'PROPOSED_PASS':'#177c77','REVIEW':'#ce7b1b','EXCLUDE':'#c6cbd1'}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def csvout(df,p):df.to_csv(p,index=False,lineterminator='\n')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--config-dir',type=Path,help='Read edited PROPOSED lookup CSVs and candidate_filter_PROPOSED.json from this directory');args=ap.parse_args()
    external={}
    if args.config_dir:
        for key,file in [('type','typecategory_lookup_PROPOSED.csv'),('sub','subcategory_lookup_PROPOSED.csv'),('jur','jurisdiction_lookup_PROPOSED.csv')]:external[key]=pd.read_csv(args.config_dir/file)
        external['json']=json.loads((args.config_dir/'candidate_filter_PROPOSED.json').read_text())
        assert external['json']['threshold_acres']==[.5,1,2],'This diagnostic compares exactly the requested 0.5/1/2-acre scenarios'
    root=args.root.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    tables=out/'tables';maps=out/'maps';config=out/'configuration'
    for p in [tables,maps,config]:p.mkdir(exist_ok=True)
    artifacts=json.loads((root/'docs/current_artifacts.json').read_text());core=root/artifacts['core_directory']
    manifest=pd.read_csv(root/'docs/data_manifest.csv',dtype=str).set_index('repository_path')
    inputs=[core/'parks_attributes_clean.csv',core/'tract_svi_join.csv',core/'parks_geometry_repair_review.csv',root/artifacts['preferred_network_gpkg']]
    for p in inputs:assert sha(p)==manifest.loc[p.relative_to(root).as_posix(),'sha256'],f'Input hash mismatch: {p}'
    p=pd.read_csv(inputs[0],dtype={'GISPROPNUM':str,'park_property_id':str})
    t=pd.read_csv(inputs[1],dtype={'GEOID':str,'CT2020':str,'BoroCT2020':str,'FIPS_source':str})
    repairs=pd.read_csv(inputs[2],dtype={'park_property_id':str})
    assert len(p)==2061 and p.park_property_id.is_unique and len(t)==2325 and t.GEOID.is_unique
    p['borough']=p.BOROUGH.map(BORO);assert p.borough.notna().all()
    g=gpd.GeoDataFrame(p[['park_property_id','borough']].copy(),geometry=shapely.from_wkt(p.multipolygon),crs=4326).to_crs(32618)
    tg=gpd.GeoDataFrame(t[['GEOID','BoroName']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618)
    boro_files=['Manhattan','Brooklyn','Queens','Bronx','Staten_Island']
    background=gpd.GeoDataFrame(pd.concat([gpd.read_file(root/f'data/raw/osm/{n}_boundary.geojson') for n in boro_files],ignore_index=True),crs=4326).to_crs(32618)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':12,'figure.facecolor':'white','savefig.facecolor':'white'})
    def finish(fig,path,note='Draft research screen. Geographic distribution only; not service coverage.'):
        fig.text(.02,.015,note,fontsize=8,color='#4a5564');fig.savefig(path,dpi=160,bbox_inches='tight');plt.close(fig)
    def base(ax):
        background.plot(ax=ax,facecolor='#f3f4f5',edgecolor='#c9ced3',linewidth=.35);ax.set_aspect('equal');ax.set_axis_off()
    def inventory(column):
        x=p.copy();x[column]=x[column].fillna('<MISSING>')
        return x.groupby(column,dropna=False).agg(records=('park_property_id','size'),acre_p25=('acres_reported',lambda s:s.quantile(.25)),acre_median=('acres_reported','median'),acre_p75=('acres_reported',lambda s:s.quantile(.75)),acre_min=('acres_reported','min'),acre_max=('acres_reported','max')).reset_index()
    for c in ['TYPECATEGORY','SUBCATEGORY','JURISDICTION']:
        csvout(inventory(c),tables/(c.lower()+'_inventory.csv'))
        csvout(p.groupby([c,'borough'],dropna=False).size().rename('records').reset_index(),tables/(c.lower()+'_by_borough.csv'))
    csvout(p.groupby(['TYPECATEGORY','SUBCATEGORY'],dropna=False).size().rename('records').reset_index(),tables/'type_by_subcategory.csv')
    csvout(p.groupby(['TYPECATEGORY','borough']).acres_reported.describe(percentiles=[.25,.5,.75]).reset_index(),tables/'acreage_by_type_borough.csv')
    csvout(pd.concat([p.nsmallest(25,'acres_reported').assign(sample='smallest_25'),p.nlargest(25,'acres_reported').assign(sample='largest_25')])[['sample','park_property_id','display_name','borough','TYPECATEGORY','SUBCATEGORY','JURISDICTION','acres_reported']],tables/'acreage_extremes.csv')
    # Every observed category gets an explicit, editable proposal. This is NOT
    # an approved policy. Combined Triangle/Plaza is never split by name.
    allows={'Neighborhood Park','Community Park','Flagship Park','Playground','Jointly Operated Playground','Recreational Field/Courts'}
    excludes={'Garden','Cemetery','Strip'}
    lookup=[]
    for val in sorted(p.TYPECATEGORY.dropna().unique()):
        status='ALLOW' if val in allows else 'EXCLUDE' if val in excludes else 'REVIEW'
        reason=('General park/play activity category; proposed candidate universe only' if status=='ALLOW' else 'Draft conservative primary-screen exclusion; not an NYCEM rule' if status=='EXCLUDE' else 'Mixed label or operational/usable-space ambiguity; requires property evidence')
        lookup.append({'TYPECATEGORY':val,'proposed_status':status,'observed_records':int(p.TYPECATEGORY.eq(val).sum()),'basis':'RESEARCH_ASSUMPTION','reason':reason,'approved':False})
    look=pd.DataFrame(lookup)
    if external:
        rules=external['type'];assert rules.TYPECATEGORY.is_unique and rules.proposed_status.isin(['ALLOW','EXCLUDE','REVIEW']).all()
        override=rules.set_index('TYPECATEGORY').proposed_status
        assert set(look.TYPECATEGORY)<=set(override.index),'Missing observed category in supplied lookup'
        look['proposed_status']=look.TYPECATEGORY.map(override)
        look['reason']='Supplied draft lookup; not approved eligibility'
    csvout(look,config/'typecategory_lookup_PROPOSED.csv');type_map=look.set_index('TYPECATEGORY').proposed_status.to_dict()
    sub_exclude={'Greenthumb','Garden','Community Garden','Bradhurst Gardens Association','Maple Street Community Garden','Cemetery','STRIP'}
    sub_inherit={'Neighborhood Plgd','JOP','Large Park','Neighborhood Park','Flagship Park'}
    sublookup=pd.DataFrame([{'SUBCATEGORY':v,'proposed_override':'EXCLUDE' if v in sub_exclude else 'INHERIT' if v in sub_inherit else 'REVIEW','observed_records':int(p.SUBCATEGORY.eq(v).sum()),'basis':'RESEARCH_ASSUMPTION','approved':False} for v in sorted(p.SUBCATEGORY.dropna().unique())])
    if external:
        rules=external['sub'];assert rules.SUBCATEGORY.is_unique and rules.proposed_override.isin(['EXCLUDE','REVIEW','INHERIT']).all()
        override=rules.set_index('SUBCATEGORY').proposed_override
        assert set(sublookup.SUBCATEGORY)<=set(override.index),'Missing observed subtype in supplied lookup'
        sublookup['proposed_override']=sublookup.SUBCATEGORY.map(override)
    csvout(sublookup,config/'subcategory_lookup_PROPOSED.csv');sub_map=sublookup.set_index('SUBCATEGORY').proposed_override.to_dict()
    def jur(v):
        if pd.isna(v):return 'MISSING','REVIEW',False
        tokens={x.strip().upper() for x in re.split(r'[/,]',str(v)) if x.strip()}
        if tokens=={'DPR'}:return 'DPR_ONLY','PASS',False
        if 'DPR' not in tokens:return 'NON_DPR_CODED','REVIEW',False
        if tokens.intersection({'PRIVATE','LINCOLN CENTER'}):return 'DPR_JOINT_PRIVATE_OR_AMBIGUOUS','REVIEW',True
        return 'DPR_JOINT_CODED','PASS',True
    j=pd.DataFrame([jur(v) for v in p.JURISDICTION],columns=['jurisdiction_group','jurisdiction_proposed_status','joint_jurisdiction'])
    if external:
        rules=external['jur'].copy();rules.JURISDICTION=rules.JURISDICTION.fillna('<MISSING>')
        assert rules.JURISDICTION.is_unique and rules.jurisdiction_proposed_status.isin(['PASS','REVIEW']).all()
        override=rules.set_index('JURISDICTION').jurisdiction_proposed_status
        assert set(p.JURISDICTION.fillna('<MISSING>'))<=set(override.index),'Missing observed jurisdiction in supplied lookup'
        j['jurisdiction_proposed_status']=p.JURISDICTION.fillna('<MISSING>').map(override)
    p=pd.concat([p,j],axis=1)
    csvout(p.groupby(['JURISDICTION','jurisdiction_group','jurisdiction_proposed_status'],dropna=False).size().rename('records').reset_index(),config/'jurisdiction_lookup_PROPOSED.csv')
    config_json={'version':'DRAFT_2026-10-19','approved':False,'applies_to':'diagnostic sensitivity only; not accepted candidates','threshold_label':'minimum total Parks property acreage screening threshold','threshold_acres':[.5,1,2],'threshold_comparison':'>=','acres_meaning':'reported total property acreage; not usable CDP footprint or capacity','type_lookup':'typecategory_lookup_PROPOSED.csv','subcategory_lookup':'subcategory_lookup_PROPOSED.csv','jurisdiction_lookup':'jurisdiction_lookup_PROPOSED.csv','unknown_type':'REVIEW','missing_subcategory':'INHERIT_TYPE_WITH_MISSING_FLAG','rule_precedence':['collect every reason','explicit category/subcategory or retired exclusion','acreage below scenario threshold excludes for that scenario','otherwise unresolved jurisdiction or invalid original geometry means REVIEW','otherwise PROPOSED_PASS; never final eligibility'],'repairs':'unaccepted; no repair substitutes for source geometry','property_identity':'one GISPROPNUM; no merge','boundary_points_on_maps':'visual markers only, not access locations','origin_flags_proposed':{'largest_component_share_review_below':.75,'snap_review_above_m':100,'snap_strong_review_above_m':250,'automatic_drop':False},'access_fallback':None,'final_eligibility':None,'final_common_model_cohort':None,'origin_method_approval':None,'p_values':None}
    (config/'candidate_filter_PROPOSED.json').write_text(json.dumps(config_json,indent=2),encoding='utf-8')
    rows=[]
    for threshold in [.5,1,2]:
        for r in p.to_dict('records'):
            reasons=[];s=type_map.get(r['TYPECATEGORY'],'REVIEW');sub=sub_map.get(r['SUBCATEGORY'],'INHERIT' if pd.isna(r['SUBCATEGORY']) else 'REVIEW')
            reasons.append('TYPE_'+s)
            if sub!='INHERIT':reasons.append('SUBCATEGORY_'+sub)
            if sub=='EXCLUDE':s='EXCLUDE'
            elif sub=='REVIEW' and s=='ALLOW':s='REVIEW'
            if r['jurisdiction_proposed_status']=='REVIEW':
                reasons.append('JURISDICTION_REVIEW')
                if s=='ALLOW':s='REVIEW'
            acres=r['acres_reported'];area_pass=pd.notna(acres) and acres>=threshold
            if pd.isna(acres):
                reasons.append('MISSING_ACRES');s='REVIEW' if s!='EXCLUDE' else s
            elif not area_pass:reasons.append('BELOW_TOTAL_PROPERTY_ACRE_THRESHOLD');s='EXCLUDE'
            if str(r['RETIRED_normalized']).lower()=='true':reasons.append('RETIRED');s='EXCLUDE'
            if not bool(r['geometry_valid']):
                reasons.append('GEOMETRY_REPAIR_NOT_ACCEPTED')
                if s=='ALLOW':s='REVIEW'
            if pd.isna(r['SUBCATEGORY']):reasons.append('MISSING_SECONDARY_CATEGORY')
            rows.append({k:r.get(k) for k in ['park_property_id','display_name','borough','TYPECATEGORY','SUBCATEGORY','JURISDICTION','jurisdiction_group','joint_jurisdiction','acres_reported','geometry_valid']}|{'threshold_acres':threshold,'area_only_pass':area_pass,'scenario_status':'PROPOSED_PASS' if s=='ALLOW' else s,'reason_codes':';'.join(reasons),'eligibility_approved':False})
    scenarios=pd.DataFrame(rows);csvout(scenarios,tables/'candidate_scenario_property_records.csv')
    assert len(scenarios)==6183 and scenarios.groupby('threshold_acres').park_property_id.nunique().eq(2061).all()
    summaries=[]
    for threshold,x in scenarios.groupby('threshold_acres'):
        summaries.append({'threshold_acres':threshold,'properties':len(x),'area_only_pass':int(x.area_only_pass.sum()),**{k:int(x.scenario_status.eq(k).sum()) for k in ['PROPOSED_PASS','REVIEW','EXCLUDE']}})
        for col in ['borough','TYPECATEGORY']:
            z=x.groupby([col,'scenario_status']).size().unstack(fill_value=0).reindex(columns=['PROPOSED_PASS','REVIEW','EXCLUDE'],fill_value=0).reset_index()
            z['all_properties']=z[['PROPOSED_PASS','REVIEW','EXCLUDE']].sum(axis=1);z['proposed_pass_retention']=z.PROPOSED_PASS/z.all_properties
            csvout(z,tables/f'scenario_{threshold:g}_by_{col.lower()}.csv')
        csvout(x.groupby(['TYPECATEGORY','borough','scenario_status']).size().rename('records').reset_index(),tables/f'scenario_{threshold:g}_type_by_borough.csv')
    summary=pd.DataFrame(summaries);csvout(summary,tables/'candidate_scenario_summary.csv')
    passsets={v:set(scenarios.loc[scenarios.threshold_acres.eq(v)&scenarios.scenario_status.eq('PROPOSED_PASS'),'park_property_id']) for v in [.5,1,2]}
    assert passsets[2]<=passsets[1]<=passsets[.5]
    point=g.geometry.representative_point()
    fig,axes=plt.subplots(1,3,figsize=(15,7),sharex=True,sharey=True)
    for ax,th in zip(axes,[.5,1,2]):
        base(ax);data=scenarios.loc[scenarios.threshold_acres.eq(th)].set_index('park_property_id').loc[g.park_property_id]
        for status in ['EXCLUDE','REVIEW','PROPOSED_PASS']:
            mask=data.scenario_status.eq(status).to_numpy();point.loc[mask].plot(ax=ax,markersize=5 if status=='EXCLUDE' else 9,color=COLORS[status],alpha=.75)
        ax.set_title(f'{th:g} total-property acres\nProposed pass: {len(passsets[th]):,}')
    fig.legend(handles=[Line2D([0],[0],marker='o',ls='',color=COLORS[k],label=k.replace('_',' ').title()) for k in COLORS],loc='upper center',ncol=3,bbox_to_anchor=(.5,.94));fig.suptitle('Draft property-screen scenarios at a common map scale',fontsize=16,y=1.01)
    finish(fig,maps/'candidate_scenarios.png','All 2,061 properties retained in diagnostics. Display points are not entrances. Provisional geometry CRS; OSM contributors / ODbL background.')
    lost=[];fig,axes=plt.subplots(1,2,figsize=(11,7),sharex=True,sharey=True)
    for ax,(a,b) in zip(axes,[(.5,1),(1,2)]):
        base(ax);point.plot(ax=ax,markersize=3,color='#d2d7dc');mask=g.park_property_id.isin(passsets[a]-passsets[b]);point.loc[mask].plot(ax=ax,markersize=16,color='#ae3371');ax.set_title(f'{a:g} to {b:g} acres: {int(mask.sum())} proposed-pass losses')
        lost.extend({'park_property_id':v,'from_threshold':a,'to_threshold':b} for v in sorted(passsets[a]-passsets[b]))
    csvout(pd.DataFrame(lost,columns=['park_property_id','from_threshold','to_threshold']),tables/'threshold_losses.csv');finish(fig,maps/'threshold_difference.png')
    # Purposive review samples, with reproducible selection and all reasons.
    selected={}
    def sample(ids,reason):
        for i in ids:selected.setdefault(i,set()).add(reason)
    for th in [.5,1,2]:
        for borough,x in p.groupby('borough'):
            sample(x.loc[x.acres_reported.lt(th)].nlargest(2,'acres_reported').park_property_id,f'just_below_{th:g}_{borough}')
            sample(x.loc[x.acres_reported.ge(th)].nsmallest(2,'acres_reported').park_property_id,f'just_above_{th:g}_{borough}')
    one=scenarios.loc[scenarios.threshold_acres.eq(1)]
    sample(one.loc[one.scenario_status.eq('EXCLUDE')].nlargest(20,'acres_reported').park_property_id,'largest_excluded_at_1')
    sample(one.loc[one.scenario_status.eq('PROPOSED_PASS')].nsmallest(20,'acres_reported').park_property_id,'smallest_proposed_pass_at_1')
    sample(p.loc[p.TYPECATEGORY.eq('Triangle/Plaza')&p.acres_reported.ge(.5)].nlargest(15,'acres_reported').park_property_id,'large_combined_triangle_plaza')
    sample(p.loc[p.joint_jurisdiction].nlargest(12,'acres_reported').park_property_id,'joint_jurisdiction')
    sample(p.loc[p.JURISDICTION.isna()|p.TYPECATEGORY.isna()].park_property_id,'missing_primary_administrative_data')
    sample(p.loc[p.SUBCATEGORY.isna()].nlargest(8,'acres_reported').park_property_id,'missing_secondary_category')
    conflicts=p.loc[p.TYPECATEGORY.map(type_map).eq('ALLOW')&p.SUBCATEGORY.map(sub_map).isin(['EXCLUDE','REVIEW'])]
    sample(conflicts.park_property_id,'type_subcategory_conflict')
    sample(p.loc[p.JURISDICTION.fillna('').str.contains('Private|Lincoln Center|DPR,',regex=True)].park_property_id,'jurisdiction_token_edge_case')
    sample(p.loc[p.display_name.fillna('').str.contains('Utopia|Kaiser',case=False)].park_property_id,'historical_exercise_name_match_not_current_operational_status')
    review_sample=one.loc[one.park_property_id.isin(selected)].copy();review_sample['sample_reasons']=review_sample.park_property_id.map(lambda v:';'.join(sorted(selected[v])))
    csvout(review_sample,tables/'questionable_property_review_sample.csv');csvout(conflicts[['park_property_id','display_name','TYPECATEGORY','SUBCATEGORY','acres_reported']],tables/'type_subcategory_conflicts.csv')

    # Candidate eligibility and modeling-cohort flags are recommendations only.
    known_pop=float(t.E_TOTPOP.sum());valid=t.E_TOTPOP.gt(0)&t.RPL_THEMES.between(0,1)
    cohort=t[['GEOID','BoroName','CT2020','CTLabel','BoroCT2020','NTAName','NTA2020','CDTA2020','E_TOTPOP','M_TOTPOP','RPL_THEMES','match_status','geometry_valid']].copy()
    cohort['proposed_attribute_only_common_cohort']=valid
    cohort['recommendation']=np.select([t.E_TOTPOP.gt(0)&t.RPL_THEMES.isna(),t.E_TOTPOP.eq(0),t.E_TOTPOP.isna()],['exclude_both_principal_models_pending_approval','zero_population_no_positive_demand','pending_unmatched_svi'],default='same_both_models_if_spatial_conditions_pass')
    cohort['final_model_eligibility']='PENDING';csvout(cohort,tables/'demand_cohort_recommendation.csv')
    # Origin experiments do not replace the existing polygons or approve a rule.
    origins=[];origin_geoms=[];largest=[]
    for i,geom in enumerate(tg.geometry):
        parts=list(geom.geoms) if geom.geom_type=='MultiPolygon' else [geom];areas=[v.area for v in parts];idx=max(range(len(parts)),key=lambda j:(areas[j],-j));big=parts[idx];pt=big.representative_point()
        assert big.contains(pt)
        origins.append({'GEOID':t.GEOID.iloc[i],'polygon_components':len(parts),'largest_component_index':idx,'largest_component_area_share':areas[idx]/sum(areas),'inside_selected_component':True,'centroid_outside_tract':not geom.covers(geom.centroid),'origin_centroid_displacement_m':pt.distance(geom.centroid),'largest_share_below_75pct':areas[idx]/sum(areas)<.75,'method_approved':False,'crs_verified':False})
        origin_geoms.append(pt);largest.append(big)
    origin=gpd.GeoDataFrame(origins,geometry=origin_geoms,crs=32618)
    network=root/artifacts['preferred_network_gpkg'];nodes=gpd.read_file(network,layer='nodes',columns=['osmid']).to_crs(32618)
    # Stable tie resolution by shortest distance then OSM node ID.
    near=gpd.sjoin_nearest(origin,nodes,how='left',distance_col='snap_distance_m').sort_values(['GEOID','snap_distance_m','osmid']).drop_duplicates('GEOID').set_index('GEOID').loc[t.GEOID].reset_index()
    origin['nearest_node']=near.osmid.astype('int64').to_numpy();origin['snap_distance_m']=near.snap_distance_m.to_numpy()
    nearest_geo=nodes.set_index('osmid').geometry.loc[origin.nearest_node].to_list()
    origin['nearest_node_outside_tract']=[not tg.geometry.iloc[i].covers(n) for i,n in enumerate(nearest_geo)]
    origin['snap_over_100m_review']=origin.snap_distance_m.gt(100);origin['snap_over_250m_strong_review']=origin.snap_distance_m.gt(250)
    # Weak components from the checksummed directed GIS export; this graph was
    # independently archived as bidirectional with equal strong/weak counts.
    ids=nodes.osmid.astype('int64').to_list();parent={n:n for n in ids};sizes={n:1 for n in ids}
    def find(v):
        while parent[v]!=v:parent[v]=parent[parent[v]];v=parent[v]
        return v
    with sqlite3.connect(f'file:{network.as_posix()}?mode=ro',uri=True) as c:
        for u,v in c.execute('SELECT u,v FROM edges'):
            a,b=find(u),find(v)
            if a!=b:
                if sizes[a]<sizes[b]:a,b=b,a
                parent[b]=a;sizes[a]+=sizes[b]
    comp_min={}
    for n in ids:r=find(n);comp_min[r]=min(comp_min.get(r,n),n)
    component={n:comp_min[find(n)] for n in ids};component_sizes={comp_min[r]:sizes[r] for r in comp_min}
    meta=json.loads((root/artifacts['preferred_network_metadata']).read_text());assert len(component_sizes)==meta['weak_components']
    origin['nearest_node_component_id']=origin.nearest_node.map(component);origin['nearest_node_component_size']=origin.nearest_node_component_id.map(component_sizes)
    alternatives=[]
    for i in origin.index[origin.largest_share_below_75pct|origin.snap_over_100m_review]:
        candidates=nodes.sindex.query(largest[i],predicate='contains')
        if len(candidates):
            x=nodes.iloc[candidates].copy();x['dist']=x.geometry.distance(origin.geometry.iloc[i]);x=x.sort_values(['dist','osmid']);a=x.iloc[0]
            alternatives.append({'GEOID':origin.GEOID.iloc[i],'inside_node_found':True,'alternative_node':int(a.osmid),'alternative_displacement_m':a.dist,'component_id':component[int(a.osmid)],'component_size':component_sizes[component[int(a.osmid)]],'approved':False})
        else:alternatives.append({'GEOID':origin.GEOID.iloc[i],'inside_node_found':False,'approved':False})
    csvout(pd.DataFrame(alternatives),tables/'origin_inside_node_alternatives_DIAGNOSTIC.csv')
    coords=origin.to_crs(4326).geometry;origin['origin_longitude']=coords.x;origin['origin_latitude']=coords.y
    origin.drop(columns='geometry').to_csv(tables/'tract_origin_diagnostics.csv',index=False)
    origin.to_crs(4326).to_file(out/'provisional_origins.gpkg',layer='largest_component_point_on_surface',driver='GPKG')
    demand=cohort.merge(origin.drop(columns='geometry'),on='GEOID',validate='one_to_one')
    missing=demand.loc[demand.E_TOTPOP.gt(0)&demand.RPL_THEMES.isna()].copy();missing['share_of_known_NYC_SVI_population']=missing.E_TOTPOP/known_pop
    csvout(missing,tables/'eleven_populated_missing_rank_tracts.csv');csvout(demand.loc[demand.GEOID.eq('36085990100')],tables/'unmatched_tract_36085990100.csv')
    csvout(missing.groupby('BoroName').agg(tracts=('GEOID','size'),known_population=('E_TOTPOP','sum')).reset_index(),tables/'missing_rank_by_borough.csv')
    csvout(demand.groupby('nearest_node_component_id').agg(tracts=('GEOID','size'),known_population=('E_TOTPOP','sum'),proposed_common_cohort_tracts=('proposed_attribute_only_common_cohort','sum'),component_nodes=('nearest_node_component_size','first')).reset_index(),tables/'origin_component_assignments_DIAGNOSTIC.csv')
    assert len(origin)==2325 and origin.inside_selected_component.all()
    fig,ax=plt.subplots(figsize=(8,8));base(ax);origin.plot(ax=ax,color='#bdc5cc',markersize=3)
    worst=origin.nlargest(math.ceil(len(origin)*.01),'snap_distance_m');low=origin.loc[origin.largest_share_below_75pct]
    worst.plot(ax=ax,color='#b32c67',markersize=18,label='Top 1% snap distances');
    if len(low):low.plot(ax=ax,color='#135c99',markersize=26,marker='x',label='Largest-part area share <75%')
    for i in worst.index:
        a=origin.geometry.iloc[i];b=nearest_geo[i];ax.plot([a.x,b.x],[a.y,b.y],color='#b32c67',lw=.6)
    ax.set_title('Provisional tract origins requiring diagnostic attention');ax.legend(loc='lower right',fontsize=8)
    finish(fig,maps/'tract_origin_outliers.png','Proposed origins and thresholds only; shortest straight node displacement is not approved access or a walking route.')
    fig,axes=plt.subplots(2,3,figsize=(14,9))
    for ax,i in zip(axes.ravel(),origin.nlargest(6,'snap_distance_m').index):
        tg.iloc[[i]].boundary.plot(ax=ax,color='#5f6975',linewidth=.8);a=origin.geometry.iloc[i];b=nearest_geo[i]
        pad=max(150,a.distance(b)*.3);ax.set_xlim(min(a.x,b.x)-pad,max(a.x,b.x)+pad);ax.set_ylim(min(a.y,b.y)-pad,max(a.y,b.y)+pad)
        ax.scatter([a.x],[a.y],c='#135c99',s=30,label='Origin');ax.scatter([b.x],[b.y],c='#b32c67',s=30,label='Nearest node');ax.plot([a.x,b.x],[a.y,b.y],c='#b32c67',lw=.8);ax.set_aspect('equal');ax.tick_params(labelsize=7);ax.set_title(f"{origin.GEOID.iloc[i]} | {origin.snap_distance_m.iloc[i]:.0f} m")
    axes.ravel()[0].legend(fontsize=7);fig.suptitle('Six longest origin-to-node displacements | schematic, no barrier validation',fontsize=14)
    finish(fig,maps/'six_longest_origin_snaps.png')

    # Individual geometry review: undefined invalid-polygon overlay is NA,
    # never a fabricated zero symmetric difference or an automatic acceptance.
    repair_metrics=[]
    to_metric=Transformer.from_crs(4326,32618,always_xy=True).transform
    repair_folder=maps/'geometry_repairs';repair_folder.mkdir(exist_ok=True)
    for r in repairs.to_dict('records'):
        old=transform(to_metric,shapely.from_wkt(r['original_wkt']));new=transform(to_metric,shapely.from_wkt(r['proposed_wkt']))
        assert new.is_valid
        xy=re.search(r'\[([\d.+eE-]+) ([\d.+eE-]+)\]',r['original_validity_reason'])
        problem=transform(to_metric,shapely.Point(float(xy.group(1)),float(xy.group(2)))) if xy else new.representative_point()
        sym=old.symmetric_difference(new).area if old.is_valid else None
        area_delta=new.area-old.area
        metric={'park_property_id':r['park_property_id'],'original_valid':old.is_valid,'proposed_valid':new.is_valid,'original_validity_reason':r['original_validity_reason'],'proposed_validity_reason':shapely.is_valid_reason(new),'area_before_m2_DIAGNOSTIC':old.area,'area_after_m2_DIAGNOSTIC':new.area,'area_delta_m2_DIAGNOSTIC':area_delta,'area_change_percent_DIAGNOSTIC':100*area_delta/old.area,'symmetric_difference_m2':sym,'symmetric_difference_status':'DEFINED' if old.is_valid else 'UNDEFINED_INVALID_ORIGINAL_DO_NOT_INFER_ZERO','centroid_shift_m':old.centroid.distance(new.centroid),'max_bbox_coordinate_change_m':max(abs(a-b) for a,b in zip(old.bounds,new.bounds)),'boundary_hausdorff_distance_m':old.boundary.hausdorff_distance(new.boundary),'original_parts':r['original_parts'],'proposed_parts':r['proposed_parts'],'original_holes':r['original_holes'],'proposed_holes':r['proposed_holes'],'original_type':r['original_type'],'proposed_type':r['proposed_type'],'review_decision':'PENDING','review_note':'No human decision recorded; choose ACCEPT, REJECT, or DEFER','map':f"maps/geometry_repairs/{r['park_property_id']}.png"}
        repair_metrics.append(metric)
        fig,axs=plt.subplots(1,3,figsize=(14,5.2))
        for ax,geom,title,col in [(axs[0],old,'Original invalid geometry','#2475aa'),(axs[1],new,'Proposed repair','#cc6c26')]:
            gpd.GeoSeries([geom],crs=32618).boundary.plot(ax=ax,color=col,lw=.8);ax.set_title(title);ax.scatter([problem.x],[problem.y],marker='x',s=30,color='#c52c4f');ax.set_aspect('equal');ax.tick_params(labelsize=6)
        bounds=(min(old.bounds[0],new.bounds[0]),min(old.bounds[1],new.bounds[1]),max(old.bounds[2],new.bounds[2]),max(old.bounds[3],new.bounds[3]))
        span=max(bounds[2]-bounds[0],bounds[3]-bounds[1]);pad=max(span*.05,2)
        for ax in axs[:2]:ax.set_xlim(bounds[0]-pad,bounds[2]+pad);ax.set_ylim(bounds[1]-pad,bounds[3]+pad)
        gpd.GeoSeries([old],crs=32618).boundary.plot(ax=axs[2],color='#2475aa',lw=2,alpha=.8)
        gpd.GeoSeries([new],crs=32618).boundary.plot(ax=axs[2],color='#cc6c26',lw=1,linestyle='--')
        radius=max(8,min(80,span*.02));axs[2].set_xlim(problem.x-radius,problem.x+radius);axs[2].set_ylim(problem.y-radius,problem.y+radius);axs[2].set_aspect('equal');axs[2].set_title('Local linework overlay at defect');axs[2].tick_params(labelsize=6)
        fig.suptitle(f"{r['park_property_id']} | holes {r['original_holes']} to {r['proposed_holes']} | parts {r['original_parts']} to {r['proposed_parts']} | human decision pending",fontsize=12)
        fig.subplots_adjust(bottom=.18,top=.82,wspace=.4)
        finish(fig,repair_folder/(r['park_property_id']+'.png'),'Blue original / orange proposed. Area uses provisional metric CRS. Invalid-original symmetric difference is undefined; no acceptance rule applied.')
    rm=pd.DataFrame(repair_metrics);csvout(rm,tables/'park_geometry_review_DECISIONS_PENDING.csv')
    assert len(rm)==14 and rm.proposed_valid.all() and rm.review_decision.eq('PENDING').all()
    source_summary={'generated_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'input_sha256':{str(p.relative_to(root)):sha(p) for p in inputs},'policy_status':'PROPOSED_NOT_APPROVED','properties':2061,'type_categories':int(p.TYPECATEGORY.nunique()),'subcategories':int(p.SUBCATEGORY.nunique()),'missing_subcategories':int(p.SUBCATEGORY.isna().sum()),'jurisdiction_values':int(p.JURISDICTION.nunique()),'missing_jurisdiction':int(p.JURISDICTION.isna().sum()),'acre_null':int(p.acres_reported.isna().sum()),'acre_nonpositive':int(p.acres_reported.le(0).sum()),'combined_triangle_plaza':int(p.TYPECATEGORY.eq('Triangle/Plaza').sum()),'candidate_scenarios':summaries,'manual_property_sample':len(review_sample),'type_subcategory_conflicts':len(conflicts),'known_NYC_SVI_population':int(known_pop),'proposed_attribute_cohort_tracts':int(valid.sum()),'proposed_attribute_cohort_population':int(t.loc[valid,'E_TOTPOP'].sum()),'missing_rank_populated_tracts':len(missing),'missing_rank_population':int(missing.E_TOTPOP.sum()),'missing_rank_population_share':float(missing.E_TOTPOP.sum()/known_pop),'origin_diagnostics':{'origins':len(origin),'largest_share_below_75pct':int(origin.largest_share_below_75pct.sum()),'snap_over_100m':int(origin.snap_over_100m_review.sum()),'snap_over_250m':int(origin.snap_over_250m_strong_review.sum()),'snap_min_m':float(origin.snap_distance_m.min()),'snap_median_m':float(origin.snap_distance_m.median()),'snap_p95_m':float(origin.snap_distance_m.quantile(.95)),'snap_max_m':float(origin.snap_distance_m.max()),'weak_components_used':int(origin.nearest_node_component_id.nunique()),'final_origin_method_approved':False,'barrier_or_route_validation':False},'geometry_proposals':14,'geometry_approved':0,'raw_files_modified':False,'optimization_started':False,'cost_matrix_created':False,'crs_limit':'CSV WKT assumed EPSG:4326; diagnostics projected to EPSG:32618 meters. Source CSV CRS confirmation and origin policy remain pending.'}
    source_summary['configuration_sha256']={f.name:sha(f) for f in config.iterdir() if f.is_file()}
    source_summary['generator_sha256']=sha(Path(__file__))
    (out/'diagnostic_summary.json').write_text(json.dumps(source_summary,indent=2),encoding='utf-8')
    gallery='<!doctype html><meta charset="utf-8"><title>Integration diagnostics</title><style>body{font:16px system-ui;margin:30px;max-width:1400px}img{max-width:100%;border:1px solid #ddd}section{margin:35px 0}</style><h1>Draft integration diagnostics</h1><p>Research proposals only. No candidates, origins, repair decisions, or model cohorts are approved. Maps show distributions and QA, not service coverage.</p>'
    for file in sorted(maps.rglob('*.png')):gallery+=f'<section><h2>{file.stem.replace("_"," ")}</h2><img src="{file.relative_to(out).as_posix()}" alt="{file.stem}"></section>'
    (out/'map_gallery.html').write_text(gallery,encoding='utf-8')
    print(json.dumps(source_summary,indent=2))
if __name__=='__main__':main()
