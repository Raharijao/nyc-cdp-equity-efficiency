import sqlite3,collections
p=r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency\data\interim\osm_snapshot_20261018T174221Z\nyc_walk.gpkg'
c=sqlite3.connect('file:'+p.replace('\\','/')+'?mode=ro',uri=True)
a={(u,v,k):l for u,v,k,l in c.execute('select u,v,key,length from edges')}
bad=[(u,v,k,l,a.get((v,u,k))) for (u,v,k),l in a.items() if (v,u,k) not in a or abs(a[(v,u,k)]-l)>1e-8]
print('same-key mismatches',len(bad)); print(bad[:15])
pairs=collections.defaultdict(list)
for (u,v,k),l in a.items():pairs[u,v].append(l)
missing=[(u,v) for u,v in pairs if (v,u) not in pairs]; dif=[(u,v,pairs[u,v],pairs[v,u]) for u,v in pairs if (v,u) in pairs and sorted(pairs[u,v])!=sorted(pairs[v,u])]
print('missing reversed pair',len(missing),'length-list mismatches',len(dif)); print(dif[:8])
