"""Read-only verification of existing inputs and results; no optimization imports."""
from pathlib import Path
import csv, collections, hashlib, json, sqlite3, sys, argparse
import numpy as np
from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
csv.field_size_limit(50_000_000)
ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
REPO=args.repo.resolve();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
def read(rel):
    with (REPO/rel).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(name,x): (OUT/name).write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def csvout(name,records):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)

protected=[]
for rel in ['outputs/approved_midterm_matrix_2026-10-25','outputs/modeling_2026-10-28','src/models','docs/modeling','docs/candidate_screen_proposal_2026-10-19']:
    protected.extend(p for p in (REPO/rel).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
for rel in ['data/raw/parks/Parks_Properties_20261018.csv','data/raw/census_tracts/2020_Census_Tracts_20261018.csv','data/raw/census_tracts/Documentation_NYC_2020_Census_Tracts.pdf']:
    protected.append(REPO/rel)
protected.extend(p for p in (REPO/'docs/midterm_paper_2026-10-28').glob('*') if p.is_file())
snapshot={p.relative_to(REPO).as_posix():sha(p) for p in sorted(set(protected))}
if not (OUT/'integrity_before.json').exists():dump('integrity_before.json',snapshot)
else:assert snapshot==json.loads((OUT/'integrity_before.json').read_text(encoding='utf-8'))

core='data/interim/core_66d52f0a53d01ca6/'
raw=read('data/raw/parks/Parks_Properties_20261018.csv')
parks=read(core+'parks_attributes_clean.csv')
screen=read('outputs/midterm_integration_2026-10-25/tables/all_property_screen_and_access.csv')
repairs=read('outputs/midterm_integration_2026-10-25/tables/accepted_geometry_repairs.csv')
assert len(raw)==len(parks)==len(screen)==2061
assert len({r['GISPROPNUM'] for r in raw})==2061
typ={r['TYPECATEGORY']:r['proposed_status'] for r in read('docs/candidate_screen_proposal_2026-10-19/typecategory_lookup_PROPOSED.csv')}
sub={r['SUBCATEGORY']:r['proposed_override'] for r in read('docs/candidate_screen_proposal_2026-10-19/subcategory_lookup_PROPOSED.csv')}
jur={r['JURISDICTION']:r['jurisdiction_proposed_status'] for r in read('docs/candidate_screen_proposal_2026-10-19/jurisdiction_lookup_PROPOSED.csv')}
screenby={r['park_property_id']:r for r in screen}; branches=collections.Counter(); detail=[]
for r in parks:
    ty=typ.get(r['TYPECATEGORY'],'REVIEW');su=sub.get(r['SUBCATEGORY'],'REVIEW');ju=jur.get(r['JURISDICTION'],'REVIEW')
    if r['RETIRED_normalized'].lower()=='true':status='EXCLUDE';branch='1 retired'
    elif (ty=='ALLOW' and su=='EXCLUDE') or (ty=='EXCLUDE' and su=='INHERIT'):status='REVIEW';branch='2 category conflict'
    elif ty=='EXCLUDE' or su=='EXCLUDE':status='EXCLUDE';branch='3 excluded category/subcategory'
    elif ty!='ALLOW' or su!='INHERIT' or ju!='PASS':status='REVIEW';branch='4 unresolved category/jurisdiction'
    else:status='ALLOW';branch='5 allowed'
    actual=screenby[r['park_property_id']]
    assert actual['category_status']==status
    eligible=status=='ALLOW' and float(r['acres_reported'])>=1
    assert eligible==(actual['attribute_eligible']=='True')
    branches[branch]+=1
    detail.append({'property':r['park_property_id'],'branch':branch,'status':status,'category_ready':ty=='ALLOW' and su=='INHERIT','jurisdiction_pass':ju=='PASS','attribute_eligible':eligible,'routable':actual['preliminary_candidate_routable']=='True'})
allowed=sum(x['status']=='ALLOW' for x in detail);eligible=sum(x['attribute_eligible'] for x in detail);routable=sum(x['routable'] for x in detail)
assert eligible==629 and routable==431 and eligible-routable==198
stages=[
dict(rule='Source records and identity property mapping',rationale='One GISPROPNUM per property; no dissolving or merging',removed=0,remaining=2061),
dict(rule='Fourteen geometry repairs in analysis copies',rationale='Restore valid polygon geometry; no properties removed',removed=0,remaining=2061),
dict(rule='Combined retired/category/subcategory/jurisdiction rules',rationale='Retain only ALLOW; exclusions and review holds do not enter the candidate universe',removed=2061-allowed,remaining=allowed),
dict(rule='Reported total acreage at least one acre',rationale='Researcher-selected removal of very small properties',removed=allowed-eligible,remaining=eligible),
dict(rule='At least one validated boundary-crossing proxy',rationale='Require computationally usable pedestrian access',removed=eligible-routable,remaining=routable)]
csvout('candidate_screening_verified.csv',stages);csvout('candidate_rule_branches.csv',[dict(branch=k,properties=v) for k,v in sorted(branches.items())])
counts={'source_records':len(raw),'unique_properties':2061,'source_geometry_rows':2061,'invalid_geometries_repaired':len(repairs),'merged_properties':0,'combined_allowed':allowed,'attribute_eligible':eligible,'routable':routable,'eligible_no_proxy':198,'branch_counts':dict(branches),'category_ready_jurisdiction_not_pass':sum(x['category_ready'] and not x['jurisdiction_pass'] for x in detail),'metadata_note':'Geometry rows are feature records, not counts of polygon parts. Combined decision branches precede acreage; jurisdiction is not a separate global filter.'}

tr=read('data/raw/census_tracts/2020_Census_Tracts_20261018.csv');bygeo={r['GEOID']:r for r in tr}
clean=read(core+'tract_svi_join.csv')
assert len(bygeo)==2325 and len(clean)==2325
assert all((r['NTA2020'],r['NTAName'])==(bygeo[r['GEOID']]['NTA2020'],bygeo[r['GEOID']]['NTAName']) for r in clean)
pkg=REPO/'outputs/approved_midterm_matrix_2026-10-25/final_midterm_universe_PROVISIONAL.gpkg'
with sqlite3.connect(pkg.as_uri()+'?mode=ro',uri=True) as c:
    nta_map=dict(c.execute('select GEOID,NTAName from all_tracts_with_cohort_flags'))
assert len(nta_map)==2325 and all(nta_map[k]==r['NTAName'] for k,r in bygeo.items())
changes=read('outputs/modeling_2026-10-28/tables/tract_changes_p020.csv')
assert all(r['NTAName']==bygeo[r['GEOID']]['NTAName'] for r in changes)
group=collections.defaultdict(list)
for r in changes:
    assert r['NTAName'] and bygeo[r['GEOID']]['NTA2020']
    group[(r['borough'],r['NTAName'])].append(r)
actual_nta=read('outputs/modeling_2026-10-28/tables/descriptive_NTA_change_summary.csv');residuals=[]
for r in actual_nta:
    members=group[(r['borough'],r['NTAName'])];pop=sum(float(x['E_TOTPOP']) for x in members)
    delta=sum(float(x['E_TOTPOP'])*float(x['delta_B_minus_A_m']) for x in members)/pop
    assert pop==float(r['modeled_population']) and abs(delta-float(r['population_weighted_delta_m']))<1e-9
    residuals.append(abs(delta-float(r['population_weighted_delta_m'])))
assert len(group)==len(actual_nta)
names=collections.defaultdict(set)
for r in tr:names[(r['BoroName'],r['NTAName'])].add(r['NTA2020'])
assert all(len(v)==1 for v in names.values())
metadata='\n'.join(p.extract_text() for p in PdfReader(REPO/'data/raw/census_tracts/Documentation_NYC_2020_Census_Tracts.pdf').pages)
assert 'Edition 26B' in metadata and '2020 Neighborhood Tabulation Area' in metadata
nta={'source':'NYC DCP New York City Census Tracts (2020 US Census), archived CSV 20261018','associated_metadata_edition':'26B','metadata_publication':'2026-05-19','identifiers':['GEOID','NTA2020','NTAName'],'assignment':'Source-provided tract attributes retained through one-to-one GEOID merges; no centroid, representative-point, overlap, or separate NTA polygon join','boundary_handling':'No boundary mismatch allocation performed: one source NTA per tract; every modeled tract has a nonempty code/name. Grouping by borough and name maps uniquely to NTA2020.','modeled_tracts_checked':len(changes),'NTA_groups_recomputed':len(group),'max_mean_residual_m':max(residuals),'provenance_limit':'Associated metadata documents edition 26B; the historical CSV download receipt is unavailable, so its exact edition is not independently certified byte-for-byte against that release.'}

matrix=REPO/'outputs/approved_midterm_matrix_2026-10-25/preliminary_walking_distance_m.npz'
with np.load(matrix,allow_pickle=False) as z:D=z['distance_m'];geo=z['GEOID'];ids=z['GISPROPNUM']
patterns,inv=np.unique(np.isfinite(D),axis=0,return_inverse=True)
assert len(patterns)==2 and not np.any(patterns[0]&patterns[1]) and np.all(patterns[0]|patterns[1])
blocks=[]
for g,pat in enumerate(patterns):
    gg=geo[inv==g];jj=ids[pat]
    si=all(str(x).startswith('36085') for x in gg)
    assert all((str(x).startswith('36085'))==si for x in gg)
    assert all(str(x).startswith('R')==si for x in jj)
    assert np.isfinite(D[np.ix_(inv==g,pat)]).all()
    assert np.isposinf(D[np.ix_(inv==g,~pat)]).all()
    blocks.append(dict(region='Staten Island' if si else 'Mainland',tracts=len(gg),candidates=len(jj)))
assert D.shape==(2226,431) and np.isfinite(D).sum()==827895 and np.isposinf(D).sum()==131511
matrix_info={'sha256':sha(matrix),'shape':list(D.shape),'finite_pairs':int(np.isfinite(D).sum()),'forbidden_pairs':int(np.isposinf(D).sum()),'blocks':blocks,'necessary_and_sufficient_one_site_each':True}

runs=REPO/'outputs/modeling_2026-10-28/runs';metrics=[]
for f in sorted(runs.iterdir()):
    if not (f/'result.json').exists():continue
    r=json.loads((f/'result.json').read_text());a=read((f/'tract_assignments.csv').relative_to(REPO));columns=sorted(int(np.where(ids==j)[0][0]) for j in r['selected_ids'])
    chosen=np.array(columns)[np.argmin(D[:,columns],axis=1)];dist=D[np.arange(len(geo)),chosen]
    assert [x['GEOID'] for x in a]==geo.tolist() and [x['candidate_id'] for x in a]==ids[chosen].tolist()
    assert np.allclose([float(x['distance_m']) for x in a],dist,rtol=0,atol=1e-9)
    P=np.array([float(x['E_TOTPOP']) for x in a]);S=np.array([float(x['RPL_THEMES']) for x in a]);high=S>=.75
    assert P.sum()==8594727 and high.sum()==963 and P[high].sum()==4101777
    mean=float(P@dist/P.sum());hm=float(P[high]@dist[high]/P[high].sum())
    assert abs(mean-r['mean_m'])<1e-8 and abs(hm-r['high_svi_mean_m'])<1e-8
    assert np.isclose((P*(1+r['alpha']*S))@dist,r['objective_person_m'],rtol=1e-12)
    metrics.append(dict(run_id=f.name,mean_m=mean,high_svi_mean_m=hm,status='PASS'))
assert len(metrics)==10
dump('verification_findings.json',dict(candidate=counts,nta=nta,matrix=matrix_info,runs=metrics,optimization_rerun=False))
print(json.dumps(dict(candidate=counts,nta=nta,matrix=matrix_info,saved_runs_verified=len(metrics),protected_files=len(snapshot)),indent=2,ensure_ascii=False))
