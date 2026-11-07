"""Read-only official metadata/sample evidence; never replace archived datasets."""
from pathlib import Path
import csv,json,re,urllib.request,urllib.parse,datetime,hashlib
OUT=Path('outputs/final_prematrix_review_2026-10-25/evidence')
def fetch(url,name):
    try:
        with urllib.request.urlopen(url,timeout=45) as r:b=r.read()
        (OUT/name).write_bytes(b)
        return {'url':url,'file':name,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'status':'READ_OK'}
    except Exception as ex:return {'url':url,'status':'ERROR','error':str(ex)}
def main():
    csv.field_size_limit(20000000);records=[]
    specs=[('63ge-mke6','data/raw/census_tracts/2020_Census_Tracts_20261018.csv','GEOID','BoroName','the_geom'),('enfh-gkve','data/raw/parks/Parks_Properties_20261018.csv','GISPROPNUM','BOROUGH','multipolygon')]
    for dataset,path,key,borough,geom in specs:
        rows=list(csv.DictReader(Path(path).open(encoding='utf-8-sig')));chosen=[]
        for b in sorted({r[borough] for r in rows}):
            group=sorted((r for r in rows if r[borough]==b),key=lambda r:r[key]);chosen.extend([group[0][key],group[-1][key]])
        assert all(re.fullmatch('[A-Za-z0-9]+',s) for s in chosen)
        params={'$select':key.lower()+','+geom,'$where':key.lower()+" in ("+','.join("'"+x+"'" for x in chosen)+')','$limit':'20'}
        url='https://data.cityofnewyork.us/resource/'+dataset+'.json?'+urllib.parse.urlencode(params)
        result=fetch(url,dataset+'_geometry_samples.json');result.update(local_source=path,sample_ids=chosen,purpose='CRS/source verification only; no replacement or cleaning')
        records.append(result)
    # Archived service-area CSV is not an input to current routing, but still audited.
    url='https://api.us.socrata.com/api/catalog/v1?'+urllib.parse.urlencode({'search_context':'data.cityofnewyork.us','q':'Walk to a Park Service Area','limit':5})
    records.append(fetch(url,'service_area_catalog.json'))
    (OUT/'official_fetch_log.json').write_text(json.dumps({'retrieved_date':'2026-10-25','requests':records},indent=2))
    print(json.dumps(records,indent=2))
if __name__=='__main__':main()
