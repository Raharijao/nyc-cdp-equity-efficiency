import sqlite3
p=r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency\data\interim\osm_snapshot_20261018T174221Z\nyc_walk.gpkg'
c=sqlite3.connect('file:'+p.replace('\\','/')+'?mode=ro',uri=True)
for col in ['bridge','tunnel','layer','foot','access']:
 print(col,c.execute('select '+col+',count(*) from edges group by '+col+' order by count(*) desc limit 8').fetchall())
