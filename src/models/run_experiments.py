"""Run from project root: python src/models/run_experiments.py [--restarts 12]."""
from pathlib import Path
import argparse,hashlib,json,time,platform,sys,itertools,subprocess
import importlib.metadata as im
import numpy as np,pandas as pd,psutil
from pmedian import descent,best_swap,greedy_add,reconstruct,metrics

BASE=Path('outputs/approved_midterm_matrix_2026-10-25')
OUT=Path('outputs/modeling_2026-10-28')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--restarts',type=int);args=ap.parse_args()
    cfg=json.loads(Path('docs/modeling/experiment_config.json').read_text())
    if args.restarts:cfg['restarts']=args.restarts
    for sub in ['runs','tables','figures','maps','reports','logs','evidence']:(OUT/sub).mkdir(parents=True,exist_ok=True)
    if (OUT/'experiment_configuration.json').exists():
        assert json.loads((OUT/'experiment_configuration.json').read_text())==cfg,'Existing experiment configuration differs: preserve results and use a new versioned output directory.'
    dump(OUT/'experiment_configuration.json',cfg)
    before={p.as_posix():sha(p) for p in BASE.rglob('*') if p.is_file()}
    protected=pd.read_csv('outputs/midterm_integration_2026-10-25/tables/protected_inputs_verified_after.csv')
    for r in protected.itertuples():assert sha(r.path)==r.sha256
    dump(OUT/'evidence/input_checksums.json',before)
    assert sha(BASE/'preliminary_walking_distance_m.npz')==cfg['matrix_sha256']
    with np.load(BASE/'preliminary_walking_distance_m.npz',allow_pickle=False) as z:
        D=np.ascontiguousarray(z['distance_m']);geo=z['GEOID'];ids=z['GISPROPNUM']
    t=pd.read_csv(BASE/'tables/tract_index.csv',dtype={'GEOID':str});c=pd.read_csv(BASE/'tables/candidate_property_index.csv')
    P=t.E_TOTPOP.to_numpy();S=t.RPL_THEMES.to_numpy()
    assert np.array_equal(t.GEOID,geo) and np.array_equal(c.park_property_id,ids)
    assert D.shape==(2226,431) and np.isfinite(D).sum()==827895 and (~np.isfinite(D)).sum()==131511
    assert P.sum()==8594727 and (P>0).all() and np.isfinite(S).all() and ((S>=0)&(S<=1)).all() and not np.isnan(D).any() and (D>=0).all()
    assert len(set(ids))==431 and len(set(geo))==2226 and np.array_equal(P*(1+0*S),P)
    patterns,inv=np.unique(np.isfinite(D),axis=0,return_inverse=True)
    groups=[np.where(p)[0] for p in patterns]
    assert len(groups)==2 and not set(groups[0])&set(groups[1]) and sum(map(len,groups))==431
    feasibility={'status':'PASS','matrix_shape':list(D.shape),'population':int(P.sum()),'finite_pairs':int(np.isfinite(D).sum()),'nonfinite_pairs':int((~np.isfinite(D)).sum()),'minimum_feasible_p':2,'proof':'Two disjoint complete bipartite reachability blocks. At least one facility in each is necessary and sufficient; p=1 mathematically infeasible. No borough quotas added.','blocks':[{'tracts':int((inv==g).sum()),'population':int(P[inv==g].sum()),'candidates':len(js)} for g,js in enumerate(groups)],'high_svi_tracts':int((S>=.75).sum()),'high_svi_population':int(P[S>=.75].sum()),'SVI_range':[float(S.min()),float(S.max())],'alpha0_weights_identical':True,'all_input_keys_match':True}
    dump(OUT/'input_validation.json',feasibility)
    env={'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'packages':{k:im.version(k) for k in ['numpy','scipy','numba','pandas','geopandas','matplotlib','psutil']},'memory_total_bytes':psutil.virtual_memory().total,'memory_available_bytes':psutil.virtual_memory().available,'cpus':psutil.cpu_count(),'formulation_assessment':{'direct_MILP_variables':827895+431,'binary_facility_variables':431,'continuous_assignment_variables':827895,'constraint_rows':827895+2226+1,'sparse_nonzeros':3*827895+431,'note':'Continuous assignments suffice with binary facility selection. Full finite-pair MILP pilot benchmark is separately time-limited; no candidate or pair pruning.'}}
    dump(OUT/'environment.json',env)
    print('INPUT QA PASS',feasibility,flush=True)
    # Small disconnected instance exhaustively verifies objective and swap arithmetic.
    rng=np.random.default_rng(cfg['seed']);small=rng.uniform(1,100,size=(12,8));small[:8,6:]=np.inf;small[8:,:6]=np.inf;sw=rng.integers(1,100,size=12).astype(float)
    candidates=[]
    for comb in itertools.combinations(range(8),3):
        _,dd=reconstruct(small,comb)
        if np.isfinite(dd).all():candidates.append((float(sw@dd),comb))
    exact=min(x[0] for x in candidates);tests=[]
    for value,comb in candidates:
        delta,k,j=best_swap(small,sw,np.array(comb))
        brute=0.
        for old in comb:
            for new in set(range(8))-set(comb):
                _,dd=reconstruct(small,sorted(set(comb)-{old}|{new}));brute=min(brute,float(sw@dd)-value)
        assert np.isclose(delta,brute,atol=1e-8)
        result=descent(small,sw,np.array(comb));tests.append(float(result[1]))
    assert np.isclose(min(tests),exact)
    dump(OUT/'evidence/algorithm_validation.json',{'enumerated_feasible_sets':len(candidates),'all_swap_deltas_match_exhaustive':True,'best_multistart_objective_matches_exact':True,'synthetic_exact_objective':exact,'global_optimality_applies_to_synthetic_only':True})
    solutions={};manifest=[]
    def save_manifest():pd.DataFrame(manifest).to_csv(OUT/'experiment_manifest.csv',index=False)
    def run(p,alpha,warm=None):
        key=(p,alpha);name=f'p{p:03d}_alpha{alpha:g}';folder=OUT/'runs'/name;folder.mkdir(exist_ok=True)
        w=P*(1+alpha*S);start=time.monotonic();records=[];best=None
        if (folder/'result.json').exists():
            result=json.loads((folder/'result.json').read_text())
            assert result['matrix_sha256']==cfg['matrix_sha256'] and result['restarts']==cfg['restarts'] and result['p']==p and result['alpha']==alpha
            sel=np.array([int(np.where(ids==j)[0][0]) for j in result['selected_ids']]);solutions[key]=(sel,result);manifest.append({k:v for k,v in result.items() if not isinstance(v,(list,dict))});save_manifest();return solutions[key]
        try:
            for restart in range(cfg['restarts']):
                seed=cfg['seed']+p*1000+int(alpha*100)*10+restart;rng=np.random.default_rng(seed)
                if restart==0 and warm is not None:initial=np.sort(warm)
                elif restart==0:
                    initial=np.array([js[np.argmin(w[inv==g]@D[np.ix_(inv==g,js)])] for g,js in enumerate(groups)])
                    initial=greedy_add(D,w,initial,p)
                else:
                    initial=np.array([rng.choice(js) for js in groups])
                    if restart%2:initial=greedy_add(D,w,initial,p)
                    else:initial=np.sort(np.r_[initial,rng.choice(np.setdiff1d(np.arange(431),initial),p-len(initial),replace=False)])
                tick=time.monotonic();sel,obj,iterations,delta,converged=descent(D,w,initial,cfg['max_swaps'])
                assigned,dist=reconstruct(D,sel); independent=sum(float(w[i])*float(D[i,assigned[i]]) for i in range(len(P)))
                assert len(sel)==p and len(set(sel))==p and np.isfinite(dist).all() and np.isclose(obj,independent,rtol=1e-12)
                records.append({'restart':restart,'seed':seed,'objective_person_m':obj,'swaps':iterations,'complete_1swap_local_optimum':bool(converged),'best_remaining_swap_delta_person_m':float(delta),'seconds':time.monotonic()-tick,'selected_ids':';'.join(ids[sel])})
                pd.DataFrame(records).to_csv(folder/'restart_log.csv',index=False)
                if best is None or obj<best[1]:
                    best=(sel,obj,converged);np.savez_compressed(folder/'best_checkpoint.npz',selected=sel,objective=obj)
                print(name,'restart',restart+1,'objective',round(obj,2),'swaps',iterations,flush=True)
            sel,obj,converged=best;assigned,dist=reconstruct(D,sel)
            # Independent scalar reconstruction uses all selected IDs in sorted order.
            manual=np.array([min((D[i,j],j) for j in sel)[1] for i in range(len(P))])
            assert np.array_equal(manual,assigned)
            m=metrics(dist,P,S,cfg['distance_bands_m'])
            nearest_lb=float(w@np.min(D,axis=1))
            result={'run_id':name,'p':p,'alpha':alpha,'model':'A' if alpha==0 else 'B','status':'HEURISTIC_1SWAP_LOCAL_OPTIMUM' if converged else 'HEURISTIC_ITERATION_LIMIT','globally_optimal':False,'objective_person_m':float(obj),'all_candidates_relaxation_lower_bound_person_m':nearest_lb,'certified_relative_MIP_gap':None,'seconds':time.monotonic()-start,'process_rss_bytes':psutil.Process().memory_info().rss,'process_peak_working_set_bytes':getattr(psutil.Process().memory_info(),'peak_wset',None),'restarts':cfg['restarts'],'best_restart_objective':min(r['objective_person_m'] for r in records),'worst_restart_objective':max(r['objective_person_m'] for r in records),'unique_local_facility_sets':len({r['selected_ids'] for r in records}),'near_best_sets_within_0_1pct':len({r['selected_ids'] for r in records if r['objective_person_m']<=obj*1.001}),'selected_ids':ids[sel].tolist(),'matrix_sha256':cfg['matrix_sha256'],'validation':'PASS',**m}
            a=t[['GEOID','borough','E_TOTPOP','RPL_THEMES','origin_node','component_id']].copy();a['candidate_id']=ids[assigned];a['distance_m']=dist;a['optimization_weight']=w;a['weighted_objective_contribution']=w*dist;a['high_svi']=S>=.75
            a.to_csv(folder/'tract_assignments.csv',index=False);c.iloc[sel].to_csv(folder/'selected_facilities.csv',index=False)
            worst=a.loc[[a.distance_m.idxmax()]];worst.to_csv(folder/'worst_served_tract.csv',index=False)
            dump(folder/'result.json',result);dump(folder/'validation.json',{'status':'PASS','exact_p_distinct_facilities':len(sel)==p,'all_2226_tracts_served':len(a)==2226,'all_distances_finite':True,'nearest_assignment_and_tie_break_reconstructed':True,'independent_objective_person_m':sum(a.weighted_objective_contribution),'same_frozen_universe':True,'no_global_optimum_claim':True})
            solutions[key]=(sel,result);manifest.append({k:v for k,v in result.items() if not isinstance(v,(list,dict))});save_manifest();return solutions[key]
        except Exception as e:
            manifest.append({'run_id':name,'p':p,'alpha':alpha,'status':'FAILED','error':repr(e)});save_manifest();raise
    # Pilot must pass before any batch model; p20 is reused.
    pilot=run(20,0);dump(OUT/'pilot_validation.json',{'status':'PASS','run_id':pilot[1]['run_id'],'details':'runs/p020_alpha0/validation.json','seconds':pilot[1]['seconds']})
    print('PILOT PASS; proceeding automatically',flush=True)
    for p in cfg['exploratory_p']:
        if (p,0) not in solutions:run(p,0)
    baseline=pd.DataFrame([solutions[(p,0)][1] for p in cfg['exploratory_p']]).drop(columns='selected_ids')
    assert (np.diff(baseline.mean_m)<0).all(),'Unexpected nonmonotone baseline: investigate before B'
    baseline['mean_reduction_m']=baseline.mean_m.shift()-baseline.mean_m
    baseline['reduction_per_added_facility_m']=baseline.mean_reduction_m/baseline.p.diff()
    baseline.to_csv(OUT/'tables/table2_exploratory_p.csv',index=False)
    x=np.log2(baseline.p.to_numpy());y=baseline.mean_m.to_numpy();xn=(x-x[0])/(x[-1]-x[0]);yn=(y-y[-1])/(y[0]-y[-1]);strength=(1-xn)-yn
    index=int(np.argmax(strength[1:-1]))+1;middle=int(baseline.p.iloc[index]) if strength[index]>=.05 else 20
    mainps=[5,middle,80]
    selection={'main_p':mainps,'representative_p':middle,'selected_before_Model_B':True,'rule':cfg['main_scenario_rule'],'elbow_strengths':dict(zip(baseline.p.astype(str),strength.tolist())),'baseline_means_m':dict(zip(baseline.p.astype(str),y.tolist())),'interpretation':'A descriptive transition on the explored log-p scale, not an optimal operational facility count.'}
    dump(OUT/'scenario_selection_before_model_B.json',selection);print('LOCKED SCENARIOS',selection,flush=True)
    for p in mainps:run(p,1,solutions[(p,0)][0])
    for alpha in cfg['sensitivity_alpha']:run(middle,alpha,solutions[(middle,1)][0])
    # Check whether B exposed an obviously better baseline; no concealment.
    quality=[]
    for p in mainps:
        for alpha in ([.5,1,2] if p==middle else [1]):
            sel,r=solutions[(p,alpha)];_,d=reconstruct(D,sel)
            quality.append({'p':p,'alpha':alpha,'B_population_objective_minus_A':float(P@d-solutions[(p,0)][1]['objective_person_m']),'B_weighted_objective_minus_A_set':float(r['objective_person_m']-(P*(1+alpha*S))@reconstruct(D,solutions[(p,0)][0])[1])})
    pd.DataFrame(quality).to_csv(OUT/'tables/cross_objective_quality_checks.csv',index=False)
    assert all(r['B_weighted_objective_minus_A_set']<=.01 for r in quality)
    # Any negative population cost from B is explicitly flagged for interpretation.
    dump(OUT/'quality_warnings.json',{'B_better_than_baseline_under_population_objective':[r for r in quality if r['B_population_objective_minus_A']<-.01],'global_optimality_certified':False,'reason':'Heuristic results; complete one-swap local optimality is not global optimality.'})
    for p,h in before.items():assert sha(p)==h,p
    for r in protected.itertuples():assert sha(r.path)==r.sha256
    dump(OUT/'final_input_preservation.json',{'status':'PASS','matrix_package_files_unchanged':len(before),'protected_inputs_unchanged':len(protected),'matrix_sha256':cfg['matrix_sha256']})
    print('ALL CORE EXPERIMENTS COMPLETE',flush=True)

if __name__=='__main__':main()
