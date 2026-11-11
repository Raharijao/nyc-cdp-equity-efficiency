import numpy as np
from numba import njit

@njit(cache=True)
def nearest_two(D, selected):
    n=D.shape[0]; first=np.full(n,np.inf); second=np.full(n,np.inf); owner=np.zeros(n,np.int64)
    for i in range(n):
        for k in range(len(selected)):
            v=D[i,selected[k]]
            if v<first[i]: second[i]=first[i]; first[i]=v; owner[i]=k
            elif v<second[i]: second[i]=v
    return first,second,owner

@njit(cache=True)
def best_swap(D,w,selected):
    first,second,owner=nearest_two(D,selected)
    occupied=np.zeros(D.shape[1],np.bool_)
    for j in selected:occupied[j]=True
    best=0.; remove=-1; add=-1
    for j in range(D.shape[1]):
        if occupied[j]:continue
        # Score opening j once; add the removal penalty for each possible closure.
        base=0.; penalties=np.zeros(len(selected))
        for i in range(D.shape[0]):
            new=min(first[i],D[i,j]); base+=w[i]*(new-first[i])
            penalties[owner[i]]+=w[i]*(min(second[i],D[i,j])-new)
        for k in range(len(selected)):
            delta=base+penalties[k]
            if delta<best:best=delta;remove=k;add=j
    return best,remove,add

@njit(cache=True)
def descent(D,w,selected,max_swaps=1000):
    selected=np.sort(selected.copy());iterations=0
    while iterations<max_swaps:
        first,_,_=nearest_two(D,selected); objective=np.dot(w,first)
        delta,k,j=best_swap(D,w,selected)
        if delta>=-max(.0001,objective*1e-12):return selected,objective,iterations,delta,True
        selected[k]=j; selected=np.sort(selected);iterations+=1
    first,_,_=nearest_two(D,selected)
    return selected,np.dot(w,first),iterations,best_swap(D,w,selected)[0],False

@njit(cache=True)
def greedy_add(D,w,selected,p):
    chosen=np.zeros(D.shape[1],np.bool_)
    for j in selected:chosen[j]=True
    current,_,_=nearest_two(D,selected)
    while chosen.sum()<p:
        best=np.inf;bestj=-1
        for j in range(D.shape[1]):
            if chosen[j]:continue
            value=0.
            for i in range(D.shape[0]):value+=w[i]*min(current[i],D[i,j])
            if value<best:best=value;bestj=j
        chosen[bestj]=True
        for i in range(D.shape[0]):current[i]=min(current[i],D[i,bestj])
    return np.where(chosen)[0]

def reconstruct(D,selected):
    # Sorted property IDs break ties between equally close sites.
    selected=np.sort(np.asarray(selected,dtype=np.int64))
    choices=np.argmin(D[:,selected],axis=1)
    assigned=selected[choices]
    return assigned,D[np.arange(D.shape[0]),assigned]

def weighted_quantile(distance,pop,q):
    order=np.argsort(distance,kind='stable')
    # Take the first distance where cumulative population reaches the target share.
    return float(distance[order[np.searchsorted(np.cumsum(pop[order]),q*pop.sum(),side='left')]])

def metrics(distance,pop,svi,bands):
    high=svi>=.75;out={'mean_m':float(np.average(distance,weights=pop)),
        'median_population_weighted_m':weighted_quantile(distance,pop,.5),
        'p90_population_weighted_m':weighted_quantile(distance,pop,.9),
        'max_m':float(distance.max()),'median_tract_unweighted_m':float(np.median(distance)),
        'high_svi_tracts':int(high.sum()),'high_svi_population':int(pop[high].sum()),
        'high_svi_mean_m':float(np.average(distance[high],weights=pop[high]))}
    out['mean_km']=out['mean_m']/1000
    for b in bands:
        out[f'population_within_{b}m_pct']=float(100*pop[distance<=b].sum()/pop.sum())
        out[f'high_svi_population_within_{b}m_pct']=float(100*pop[high&(distance<=b)].sum()/pop[high].sum())
    return out
