from pathlib import Path
import argparse,datetime as dt,hashlib,json
import pandas as pd,requests
URL='https://svi.cdc.gov/Documents/Data/2022/csv/states/NewYork.csv'
DOC='https://svi.cdc.gov/dataDownloads/data-download.html'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description='Compare the intake ranks with the official CDC 2022 New York state extract.');ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root.resolve()
    out=root/'data/interim/svi_rank_provenance';out.mkdir(parents=True,exist_ok=True);official=out/'NewYork_official_2022.csv'
    if not official.exists():
        r=requests.get(URL,timeout=60);r.raise_for_status();official.write_bytes(r.content)
    original=root/'data/raw/svi/CDCATSDR_SVI_2022_NYC.csv'
    a=pd.read_csv(original,dtype=str);b=pd.read_csv(official,dtype=str)
    for frame in [a,b]:
        if frame.FIPS.duplicated().any():raise ValueError('Duplicate FIPS')
    fields=['E_TOTPOP','RPL_THEMES','RPL_THEME1','RPL_THEME2','RPL_THEME3','RPL_THEME4']
    # Align by tract ID before comparing the intake and official state ranks.
    same_keys=set(a.FIPS)==set(b.FIPS);joined=a[['FIPS']+fields].merge(b[['FIPS']+fields],on='FIPS',how='outer',validate='one_to_one',suffixes=('_intake','_official'),indicator=True)
    mismatches=[];counts={}
    for f in fields:
        x=pd.to_numeric(joined[f+'_intake'],errors='raise');y=pd.to_numeric(joined[f+'_official'],errors='raise')
        bad=~(x.eq(y)|(x.isna()&y.isna()));counts[f]=int(bad.sum())
        for _,r in joined.loc[bad,['FIPS',f+'_intake',f+'_official']].iterrows():mismatches.append({'GEOID':r.FIPS,'field':f,'intake':r[f+'_intake'],'official':r[f+'_official']})
    passed=same_keys and not mismatches and len(a)==5394 and joined['_merge'].eq('both').all()
    evidence={'status':'VERIFIED_MATCH_TO_OFFICIAL_NEW_YORK_STATE_RANKS' if passed else 'UNRESOLVED_MISMATCH','comparison_time_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source_url':URL,'source_documentation_url':DOC,'source_sha256':sha(official),'intake_sha256':sha(original),'intake_rows':len(a),'official_rows':len(b),'same_fips_set':same_keys,'field_mismatch_counts':counts,'interpretation':'CDC documents that individual-state downloads rank tracts within that state. All supplied ranks and primary population were compared numerically by FIPS. Original download route remains unknown; exact value agreement supports New York state rank interpretation, not national rank interpretation. No ranks were recomputed or replaced.','input_modified':False}
    (out/'rank_universe_verification.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    pd.DataFrame(mismatches,columns=['GEOID','field','intake','official']).to_csv(out/'rank_comparison_mismatches.csv',index=False)
    print(json.dumps(evidence,indent=2))
if __name__=='__main__':main()
