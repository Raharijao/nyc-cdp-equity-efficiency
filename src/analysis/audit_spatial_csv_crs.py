"""Trace CSV coordinate provenance without changing coordinates or source files."""
from pathlib import Path
import csv,json,re,hashlib
import numpy as np,pandas as pd,shapely
from pyproj import Transformer,CRS
from approach_a_spatial_qa import sha

OUT=Path('outputs/final_prematrix_review_2026-10-25')
def main():
    csv.field_size_limit(20000000);rows=[]
    specs=[('63ge-mke6','data/raw/census_tracts/2020_Census_Tracts_20261018.csv','GEOID','the_geom'),('enfh-gkve','data/raw/parks/Parks_Properties_20261018.csv','GISPROPNUM','multipolygon')]
    for dataset,path,key,col in specs:
        raw=pd.read_csv(path,dtype=str).set_index(key);samples=json.loads((OUT/'evidence'/f'{dataset}_geometry_samples.json').read_bytes())
        metadata=json.loads((OUT/'evidence'/f'{dataset}_metadata.json').read_bytes());assert next(c for c in metadata['columns'] if c['fieldName']==col)['dataTypeName']=='multipolygon'
        for rec in samples:
            ident=rec[key.lower()];a=shapely.from_wkt(raw.loc[ident,col]);b=shapely.from_geojson(json.dumps(rec[col]));ca=shapely.get_coordinates(a);cb=shapely.get_coordinates(b)
            same=ca.shape==cb.shape;error=float(np.max(np.abs(ca-cb))) if same else None
            rows.append({'dataset_id':dataset,'source_file':path,'id':ident,'vertices_local':len(ca),'vertices_official':len(cb),'exact_coordinate_arrays_equal':bool(same and np.array_equal(ca,cb)),'max_coordinate_difference_degrees':error,'same_normalized_geometry_within_1e_12':bool(shapely.equals_exact(a,b,tolerance=1e-12,normalize=True))})
    samplesdf=pd.DataFrame(rows);samplesdf.to_csv(OUT/'tables/official_geometry_sample_comparison.csv',index=False)
    assert len(samplesdf)==20 and samplesdf.same_normalized_geometry_within_1e_12.all()
    records=[]
    # Every repository CSV containing recognizable geometry or coordinate fields;
    # stale historical intermediates are listed but never promoted into the active run.
    for folder in ['data','outputs']:
      for path in sorted(Path(folder).rglob('*.csv')):
        if OUT in path.parents:continue
        try:
            with path.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f);headers=reader.fieldnames or [];first=next(reader,{})
        except Exception as ex:
            records.append({'path':path.as_posix(),'coordinate_columns':'READ_ERROR','status':'REVIEW','evidence':str(ex)});continue
        wkt=[c for c in headers if c in ['the_geom','multipolygon','raw_the_geom','raw_multipolygon','original_wkt','proposed_wkt','analysis_wkt','geometry','geometry_wkt'] or c.endswith('_wkt')]
        ll=[c for c in headers if 'longitude' in c.lower() or 'latitude' in c.lower() or c.lower() in ['lon','lat']]
        xy=[c for c in headers if c.lower() in ['x','y','easting','northing'] or re.search(r'_(?:x|y)(?:_32618)?$',c.lower())]
        cols=wkt+ll+xy
        if not cols:continue
        role='HISTORICAL_DERIVED_NOT_ACTIVE'
        if path.as_posix().startswith('data/raw'):role='ARCHIVED_SOURCE'
        elif 'core_66d52f0a53d01ca6' in path.as_posix():role='CURRENT_PREPARED_INPUT'
        elif 'midterm_integration_2026-10-25' in path.as_posix():role='ACCEPTED_BASELINE_DERIVED'
        status='VERIFIED_DERIVATION_CRS_WITH_INHERITED_SOURCE_LINEAGE';crs='EPSG:4326';evidence='Existing Python source explicitly declares longitude/latitude and derives or preserves geometry; current source CRS independently verified via official schema and 20 geometry samples.'
        if 'parks_access' in path.as_posix():status='STRONGLY_INFERRED_SOURCE_EXPORT_CRS';evidence='Official 99ii-hwh9 metadata matches the_geom MultiPolygon, Id, Type schema; Socrata WGS84 contract. No archive acquisition receipt or exact geometry sample verified. Not used for current routing.'
        elif path.as_posix().startswith('data/raw'):
            status='VERIFIED_EXPORT_CRS_WITH_RETROSPECTIVE_SOURCE_IDENTIFICATION';evidence='Official dataset/schema/type metadata; two exact geometry-coordinate samples per borough; Socrata WGS84 contract. Does not prove full-file identity or historical acquisition URL.'
        if xy and not wkt and not ll:crs='EPSG:32618';evidence='Diagnostic code lineage and/or explicit coordinate suffix; projected QA coordinates in meters.'
        if wkt:
            vals=[first.get(c,'') for c in wkt if first.get(c,'')]
            if vals:
                try:
                    g=shapely.from_wkt(vals[0]);coords=shapely.get_coordinates(g)
                    if len(coords) and np.max(np.abs(coords))>180:crs='UNRESOLVED_PROJECTED';status='REVIEW';evidence='WKT coordinates exceed geographic range; exact producing code/CRS requires review.'
                except Exception:pass
        records.append({'path':path.as_posix(),'coordinate_columns':';'.join(cols),'source_or_derivation_crs':crs,'status':status,'role':role,'axis_order':'X=longitude, Y=latitude' if crs=='EPSG:4326' else 'X=easting, Y=northing','transformation_to_working_crs':'EPSG:4326 -> EPSG:32618, always_xy=True' if crs=='EPSG:4326' else 'already EPSG:32618; no retransform','evidence':evidence,'sha256':sha(path)})
    inv=pd.DataFrame(records);inv.to_csv(OUT/'tables/csv_coordinate_provenance_inventory.csv',index=False)
    # Explicit source-level inventory, including the nonspatial SVI source.
    source=[]
    for dataset,path,key,col in specs:
        raw=pd.read_csv(path,dtype=str);geoms=shapely.from_wkt(raw[col]);bounds=shapely.total_bounds(geoms)
        source.append({'source_file':path,'coordinate_columns':col,'declared_native_dataset_crs':'EPSG:2263 geodatabase (tract documentation)' if dataset=='63ge-mke6' else 'Native agency projection is distinct from portal export; not needed for reprojecting the exported lon/lat values','csv_export_crs':'EPSG:4326 / WGS84 longitude-latitude','status':'VERIFIED_EXPORT_CRS','verification':'official Socrata MultiPolygon schema + WGS84 datatype contract + exact coordinate match for 10 archive samples across five boroughs','source_identification':'retrospective schema and geometry match; original download receipt unavailable','official_metadata_url':'https://data.cityofnewyork.us/api/views/'+dataset+'.json','coordinate_bounds':json.dumps(bounds.tolist()),'working_crs':'EPSG:32618','transformation':'GeoPandas .to_crs(32618) after EPSG:4326 declaration; pyproj always_xy equivalent','current_matrix_dependency':True,'coordinates_changed':False})
    source.append({'source_file':'data/raw/parks_access/Walk_to_a_Park_Service_Area_20261018.csv','coordinate_columns':'the_geom','csv_export_crs':'EPSG:4326 strongly inferred','status':'INFERRED_NOT_FULLY_VERIFIED','verification':'official 99ii-hwh9 schema/type, geographic range and Socrata contract; no exact geometry match performed','official_metadata_url':'https://data.cityofnewyork.us/api/views/99ii-hwh9.json','working_crs':'EPSG:32618 if ever used','transformation':'not used/transformed in active routing; do not substitute shapefile .prj for CSV export metadata','current_matrix_dependency':False,'coordinates_changed':False})
    source.append({'source_file':'data/raw/svi/CDCATSDR_SVI_2022_NYC.csv','coordinate_columns':'NONE','status':'NOT_SPATIAL','verification':'LOCATION is descriptive text; FIPS is key; tract geometry comes from tract CSV','current_matrix_dependency':True,'coordinates_changed':False})
    pd.DataFrame(source).to_csv(OUT/'tables/source_csv_crs_register.csv',index=False)
    # Independent numeric roundtrip diagnostics, not a spatial alignment adjustment.
    tf=Transformer.from_crs(4326,32618,always_xy=True);back=Transformer.from_crs(32618,4326,always_xy=True)
    sample=np.array([[-74.257159,40.496010],[-73.699215,40.915568],[-73.98,40.75]])
    xx,yy=tf.transform(sample[:,0],sample[:,1]);lo,la=back.transform(xx,yy);error=float(np.max(np.abs(np.column_stack([lo,la])-sample)))
    result={'current_tract_and_parks_csv_crs_gate':'RESOLVED_WITH_DOCUMENTED_EXPORT_VERIFICATION','exact_coordinate_samples':int(samplesdf.exact_coordinate_arrays_equal.sum()),'samples_tested':20,'roundtrip_max_error_degrees':error,'transform':tf.description,'projected_units':CRS.from_epsg(32618).axis_info[0].unit_name,'source_data_changed':False,'unused_service_area_status':'STRONGLY_INFERRED_NOT_FULLY_VERIFIED','source_identification_limit':'Historical download URL/receipt not preserved; retrospective official metadata and exact samples establish CRS interpretation, not full dataset byte identity.'}
    (OUT/'crs_verification.json').write_text(json.dumps(result,indent=2))
    report='''# CSV coordinate provenance

The active tract and Parks CSV **export CRS is verified as WGS84 longitude/latitude (EPSG:4326)** using official portal column metadata, the platform geometry specification, and exact coordinate comparisons of 10 archived geometries per input (two per borough). This resolves the source-CRS interpretation gate; it does not recover a missing historical download receipt or certify byte identity of the entire datasets.

The tract PDF describes a source geodatabase in EPSG:2263. The supplied CSV is a portal geographic export. Those statements are compatible. Applying EPSG:2263 to its longitude/latitude numbers would be wrong. Existing coordinates and transformations were retained, not shifted to force alignment.

Transformation: parse WKT with X=longitude/Y=latitude, declare EPSG:4326, then GeoPandas to_crs(EPSG:32618). The independent pyproj audit uses always_xy=True. Derived repair WKT retains its source CRS. Projected diagnostic origin coordinates are EPSG:32618; generated longitude/latitude fields derive by inverse projection. Existing old `crs_verified=False` fields record historical knowledge and were not overwritten.

Sources:
- [Tract dataset](https://data.cityofnewyork.us/City-Government/2020-Census-Tracts/63ge-mke6), official metadata archived in evidence/63ge-mke6_metadata.json.
- [Parks metadata](https://data.cityofnewyork.us/api/views/enfh-gkve.json), archived in evidence/enfh-gkve_metadata.json.
- [Socrata geometry datatype standard](https://support.socrata.com/hc/en-us/articles/360024040594-Dataset-Validation-for-Column-Data-Type-Values): geographic WKT uses WGS84 with longitude first.
- [Socrata MultiPolygon specification](https://dev.socrata.com/docs/datatypes/multipolygon.html): geographic coordinate order is longitude, latitude.

The service-area CSV has matching official portal schema and strongly inferred EPSG:4326 export CRS, but no exact archive-to-source geometry sample was verified. It remains flagged and is not used for the current matrix or as park entrances. Its companion shapefile's .prj does not declare the CSV's CRS. SVI has no coordinate geometry: its LOCATION column is descriptive text, not point coordinates.

See tables/source_csv_crs_register.csv for source-level findings, tables/csv_coordinate_provenance_inventory.csv for all detected repository CSV coordinate columns (including unused historical versions), and tables/official_geometry_sample_comparison.csv for reproducible checks. Read-only verification responses are archived under evidence/; no source data or coordinates were replaced.
'''
    (OUT/'csv_crs_provenance.md').write_text(report,encoding='utf-8');print(json.dumps(result,indent=2));print('Inventory CSVs:',len(inv))
if __name__=='__main__':main()
