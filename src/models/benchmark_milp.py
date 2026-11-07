"""Bounded full finite-pair SciPy/HiGHS benchmark; no candidate pruning."""
from pathlib import Path
import time,json,traceback
import numpy as np,pandas as pd,psutil
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix

BASE=Path('outputs/approved_midterm_matrix_2026-10-25');OUT=Path('outputs/modeling_2026-10-28')
def main():
    start=time.monotonic();cfg=json.loads(Path('docs/modeling/experiment_config.json').read_text())
    with np.load(BASE/'preliminary_walking_distance_m.npz') as z:D=z['distance_m'];ids=z['GISPROPNUM']
    pop=pd.read_csv(BASE/'tables/tract_index.csv').E_TOTPOP.to_numpy()
    n,m=D.shape;i,j=np.where(np.isfinite(D));q=len(i);k=np.arange(q);cols=m+k
    # x variables are continuous; binary y makes the standard assignment LP integral.
    rows=np.r_[i,n+k,n+k,np.full(m,n+q)];columns=np.r_[cols,cols,j,np.arange(m)];values=np.r_[np.ones(q),np.ones(q),-np.ones(q),np.ones(m)]
    A=coo_matrix((values,(rows,columns)),shape=(n+q+1,m+q)).tocsc()
    objective=np.r_[np.zeros(m),pop[i]/pop.sum()*D[i,j]/1000]
    lower=np.r_[np.ones(n),np.full(q,-np.inf),20.];upper=np.r_[np.ones(n),np.zeros(q),20.]
    model={'variables':m+q,'constraints':n+q+1,'nonzeros':A.nnz,'binary_variables':m,'assignment_variables_continuous':q,'build_seconds':time.monotonic()-start,'sparse_array_bytes':int(A.data.nbytes+A.indices.nbytes+A.indptr.nbytes),'objective_units':'population-weighted mean km','time_limit_seconds':cfg['full_milp_pilot_time_limit_seconds'],'mip_relative_gap_target':cfg['full_milp_gap_target']}
    print('MILP benchmark',model,flush=True)
    try:
        r=milp(objective,integrality=np.r_[np.ones(m),np.zeros(q)],bounds=Bounds(0,1),constraints=LinearConstraint(A,lower,upper),options={'time_limit':cfg['full_milp_pilot_time_limit_seconds'],'mip_rel_gap':cfg['full_milp_gap_target'],'disp':True})
        model.update({'status':int(r.status),'message':r.message,'success':bool(r.success),'elapsed_seconds':time.monotonic()-start,'peak_working_set_bytes':getattr(psutil.Process().memory_info(),'peak_wset',None),'objective_mean_km':None if r.fun is None else float(r.fun),'dual_bound_mean_km':None if getattr(r,'mip_dual_bound',None) is None else float(r.mip_dual_bound),'relative_gap':None if getattr(r,'mip_gap',None) is None else float(r.mip_gap),'nodes':getattr(r,'mip_node_count',None)})
        if r.x is not None:
            sel=np.where(r.x[:m]>.5)[0];d=D[:,sel].min(axis=1)
            assert len(sel)==20 and np.isfinite(d).all()
            model['selected_ids']=ids[sel].tolist();model['recomputed_mean_m']=float(pop@d/pop.sum())
        # JSON permits no infinite solver placeholders.
        for k,v in list(model.items()):
            if isinstance(v,float) and not np.isfinite(v):model[k]=None
    except Exception as e:model.update({'status':'FAILED','message':repr(e),'traceback':traceback.format_exc()})
    (OUT/'evidence/full_milp_pilot_benchmark.json').write_text(json.dumps(model,indent=2),encoding='utf-8')
    print(json.dumps(model,indent=2),flush=True)

if __name__=='__main__':main()
