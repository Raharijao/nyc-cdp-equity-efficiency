from pathlib import Path
import requests,concurrent.futures,json
q='[out:json][timeout:90];way["highway"="cycleway"]["foot"~"^(yes|designated|permissive)$"]["access"!~"private"]["area"!~"yes"](40.46,-74.28,40.94,-73.67);(._;>;);out;'
def fetch(url):
    try:
        r=requests.get(url,params={'data':q},headers={'User-Agent':'NYC-capstone-pedestrian-network-acquisition/1.0 (OSMnx research)'},timeout=110)
        print(url,r.status_code,len(r.content),flush=True)
        d=r.json()
        if d.get('elements'):
            p=Path(__file__).parent.parent/'outputs/NYC_pedestrian_network/source_cache/pedestrian_cycleways_supplement.json'
            p.write_text(json.dumps(d),encoding='utf-8')
            print('SAVED',len(d['elements']),flush=True)
            return True
    except Exception as e: print(str(e)[:150],flush=True)
    return False
for url in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter']:
    if fetch(url):break
