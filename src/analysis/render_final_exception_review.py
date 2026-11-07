"""Classify and map all 12 cases; proposals stay separate from the accepted baseline."""
from pathlib import Path
import json,pickle,html,textwrap,collections
import pandas as pd,numpy as np,geopandas as gpd,shapely
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
OUT=Path('outputs/final_prematrix_review_2026-10-25')
CASES={
'36061007001':('B','C','Compact 14-node internal footway component was already separated from candidate-bearing components in the frozen graph. Two private access nodes further trim it. A different unflagged node exists within the same tract and 250 m.','PROJECT-LEAD DECISION REQUIRED','Review the compact-fragment origin rule and the 60.2 m alternative; keep private barriers excluded.'),
'36005026601':('C','B','Four source nodes tagged access=private sever a 7-node parking/service/footway fragment from the public network. The frozen unfiltered graph could reach the same candidate anchors. This is a policy effect, not evidence the prohibitions are wrong.','PROJECT-LEAD DECISION REQUIRED','Review the 10.1 m candidate-independent alternative outside the fragment; do not reopen private gates.'),
'36061022302':('B','','A 4-node service-way fragment (107.96 m total physical length) has no retained or frozen graph connection to candidate-bearing components.','PROJECT-LEAD DECISION REQUIRED','Review the compact-fragment rule and the 44.1 m independent alternative.'),
'36081066401':('A','','No active primary network node exists inside the largest tract polygon within 250 m of its point-on-surface. The nearest acceptable in-polygon node is 449.2 m away. This is an origin-envelope failure, not physical isolation.','TEMPORARILY EXCLUDE WITH DOCUMENTED LIMITATION','Recommend temporary midterm hold only with project-lead approval, or an explicit alternative origin/envelope rule; do not silently widen 250 m.'),
'36081045500':('B','','A 10-node internal footway system (about 1,024 m length, 355 m footprint diagonal) is disconnected already in the frozen graph; no Parks property intersects the component.','PROJECT-LEAD DECISION REQUIRED','Review the compact-local rule and the 55.9 m independent alternative.'),
'36047009002':('B','','A 4-node steps/footway fragment (51.5 m total length, 34.9 m footprint) is disconnected already in the frozen graph.','PROJECT-LEAD DECISION REQUIRED','Review the fragment rule and the 108.8 m independent alternative.'),
'36081152901':('D','B','The 12-node designated-path component lies inside Q411 Douglaston Park Golf Course (Managed Sites, under category review). It has no boundary crossing in the existing extraction and no connection to any of the 431 routable candidates. The proposed rule instead selects another local component, still without candidate access.','PROJECT-LEAD DECISION REQUIRED','Do not approve the golf-course property or invent an entrance. Decide a documented temporary hold or commission access/origin review; the compact-fragment rule alone does not resolve it.'),
'36047016400':('A','C','No active primary node is available within 250 m inside the largest polygon. The original nearest node is isolated by an explicit private-access node; the nearest acceptable in-polygon node is 384.7 m away.','TEMPORARILY EXCLUDE WITH DOCUMENTED LIMITATION','Recommend temporary midterm hold with approval, or an approved origin exception. Preserve private-access exclusions.'),
'36005009600':('B','','A 4-node parking-aisle component (99.0 m total physical length) is disconnected already in the frozen graph. A nearest unflagged in-polygon node exists within the envelope.','PROJECT-LEAD DECISION REQUIRED','Review the fragment rule and the 84.4 m independent alternative.'),
'36061020300':('C','','A 180-node institutional footway/steps component is disconnected by 13 excluded physical edges at no/private-access nodes or ways. It reached the same candidate anchors before restrictions. The compact-fragment rule deliberately does not reject this larger network.','PROJECT-LEAD DECISION REQUIRED','Review individual origin node 7629434156, 120.3 m from the conceptual origin: the nearest acceptable node outside the current component, in the same largest polygon, selected without candidate reachability. Keep all access prohibitions; alternative is not adopted.'),
'36085029102':('A','','No active primary node lies inside the largest polygon within 250 m. The nearest acceptable in-polygon node is 337.9 m away; the original nearby street node is outside the search envelope.','TEMPORARILY EXCLUDE WITH DOCUMENTED LIMITATION','Recommend temporary midterm hold only with approval, or an explicit origin-envelope exception.'),
'36085014606':('F','D','A 76-node, 6.62 km street/service network including Amboy Road is separated already in the frozen graph. It intersects no Parks property and has no candidate crossing. Nearby other-component nodes do not establish a legal/topological connection. Size alone is not evidence this is a trivial fragment.','PROJECT-LEAD DECISION REQUIRED','Review individual origin node 10699838939, 94.6 m from the conceptual origin: nearest acceptable node outside the current component, within the same largest polygon, selected without candidate reachability. Do not reject all <100-node components or add a connector. Alternative is not adopted.')}

def main():
    with (OUT/'evidence/review_context.pkl').open('rb') as f:c=pickle.load(f)
    rec=pd.read_csv(OUT/'tables/12_exception_detailed_evidence.csv',dtype={'GEOID':str});attempt=pd.read_csv(OUT/'tables/origin_attempted_nodes.csv',dtype={'GEOID':str,'node':'Int64'})
    proposal=pd.read_csv(OUT/'tables/proposed_rule_12_exception_simulation.csv',dtype={'GEOID':str,'proposed_node_DIAGNOSTIC_ONLY':'Int64'}).set_index('GEOID')
    nearest=pd.read_csv(OUT/'tables/nearest_routable_properties.csv',dtype={'GEOID':str});edges=c['edges'];nodes=c['nodes'];nodegeom=c['nodegeom'];tg=c['tg'];pg=c['pg'];cp=c['cp'];ev=c['ev']
    classes={'A':'origin-representation problem','B':'isolated/trivial network-component artifact','C':'access-policy/restriction artifact','D':'candidate-access coverage gap','E':'genuine geographic/network separation','F':'unresolved/other'}
    throughnodes=set()
    import ast
    for r in edges.loc[edges.retained].itertuples():
        ids=ast.literal_eval(str(r.osmid)) if str(r.osmid).startswith('[') else [int(r.osmid)]
        if any(c['ways'][int(w)].get('highway') in {'residential','living_street','unclassified','tertiary','secondary','primary','trunk','road'} for w in ids):throughnodes.update([r.u,r.v])
    ntree=shapely.STRtree(nodes.geometry.to_numpy());extras=[];props=[];rows=[];barriers=[]
    for r in rec.itertuples():
        cat,secondary,reason,recommend,action=CASES[r.GEOID];pr=proposal.loc[r.GEOID]
        d=r._asdict();d.pop('Index',None);d.update(cause_class=cat,cause=classes[cat],secondary_class=secondary,cause_confidence='EVIDENCE_SUPPORTED_WORKING_CLASSIFICATION_NOT_FIELD_PROOF',reason_no_approved_finite_route=reason,recommendation=recommend,recommended_action=action,proposal_node=pr.proposed_node_DIAGNOSTIC_ONLY,proposal_pos_distance_m=pr.proposed_pos_distance_m,proposal_postselection_reaches_candidate=pr.post_selection_reaches_candidate,approved_fix_applied=False,physically_unreachable_confirmed=False)
        rows.append(d)
        poly=tg.loc[r.GEOID].geometry;big=max(poly.geoms,key=lambda p:p.area) if poly.geom_type=='MultiPolygon' else poly;pos=big.representative_point()
        ni=nodes.iloc[ntree.query(big,predicate='covers')].copy();ni['distance_m']=ni.geometry.distance(pos);ni=ni.loc[ni.osmid.isin(throughnodes)].sort_values(['distance_m','osmid'])
        if len(ni):
            rr=ni.iloc[0];extras.append({'GEOID':r.GEOID,'diagnostic_rule':'nearest retained through-street-incident node in same largest polygon; independent of candidates','node':int(rr.osmid),'distance_m':rr.distance_m,'within_250m':rr.distance_m<=250,'component_id':c['cm'][int(rr.osmid)],'component_size':c['sizes'][c['cm'][int(rr.osmid)]],'post_selection_reaches_candidate':int(rr.osmid) in c['reach'],'adopted':False})
        compedges=edges.loc[edges.retained&edges.component_id.eq(r.primary_component_id)]
        if r.primary_component_size<1000 and len(compedges):
            geom=shapely.union_all(compedges.geometry)
            touched=pg.loc[pg.geometry.intersects(geom)]
            for pp in touched.itertuples():props.append({'GEOID':r.GEOID,'property':pp.park_property_id,'name':pp.display_name,'category':pp.TYPECATEGORY,'attribute_eligible':pp.attribute_eligible,'routable':pp.preliminary_candidate_routable})
        near=nearest.loc[nearest.GEOID.eq(r.GEOID)];pids=near.park_property_id.tolist();targetpts=[]
        for pid in pids:
            ppx=cp.loc[cp.park_property_id.eq(pid)];targetpts.append(ppx.loc[ppx.geometry.distance(pos).idxmin()].geometry)
        at=attempt.loc[attempt.GEOID.eq(r.GEOID)].copy();at['geometry']=[nodegeom[int(n)] for n in at.node];ag=gpd.GeoDataFrame(at,geometry='geometry',crs=32618)
        if pd.notna(pr.proposed_node_DIAGNOSTIC_ONLY) and int(pr.proposed_node_DIAGNOSTIC_ONLY) not in set(at.node):
            n=int(pr.proposed_node_DIAGNOSTIC_ONLY);ag=pd.concat([ag,gpd.GeoDataFrame([{'GEOID':r.GEOID,'node':n,'geometry':nodegeom[n]}],crs=32618)],ignore_index=True)
        manual_node={'36061020300':7629434156,'36085014606':10699838939}.get(r.GEOID)
        if manual_node is not None:
            ag=pd.concat([ag,gpd.GeoDataFrame([{'GEOID':r.GEOID,'node':manual_node,'geometry':nodegeom[manual_node]}],crs=32618)],ignore_index=True)
        bounds=shapely.union_all([poly,*targetpts,*ag.geometry]).bounds;pad=max(100,(bounds[2]-bounds[0])*.06,(bounds[3]-bounds[1])*.06)
        overview=shapely.box(bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad);detail=pos.buffer(550).envelope
        fig,axs=plt.subplots(1,2,figsize=(16,8))
        for ax,extent,title in zip(axs,[overview,detail],['Whole tract and nearby routable properties','Origin and network detail (250 m search circle)']):
            gpd.GeoSeries([poly],crs=32618).plot(ax=ax,facecolor='#e9eff6',edgecolor='#536f91',linewidth=1,alpha=.65)
            le=edges.iloc[edges.sindex.query(extent,predicate='intersects')]
            for retain,col,width in [(True,'#b7bec5',.55),(False,'#b96d72',1.1)]:
                part=le.loc[le.retained.eq(retain)]
                if len(part):part.plot(ax=ax,color=col,linewidth=width)
            selected=le.loc[le.retained&le.component_id.eq(r.primary_component_id)]
            if len(selected):selected.plot(ax=ax,color='#644b91',linewidth=1.6)
            localparks=pg.iloc[pg.sindex.query(extent,predicate='intersects')]
            if len(localparks):localparks.plot(ax=ax,facecolor='#c9e7cd',edgecolor='#599066',alpha=.35)
            for pid,pt in zip(pids,targetpts):
                ax.scatter(pt.x,pt.y,marker='*',c='#08783c',s=85,zorder=8);ax.annotate(pid,(pt.x,pt.y),xytext=(5,5),textcoords='offset points',fontsize=8,color='#05672e')
            local_ev=ev.iloc[ev.sindex.query(extent,predicate='intersects')]
            def relevant_barrier(raw):
                ts=json.loads(raw)
                return ts.get('access') in ['no','private'] or ts.get('foot') in ['no','private'] or ts.get('locked')=='yes' or ts.get('barrier','') not in ['','kerb','bollard','cycle_barrier','entrance']
            special=local_ev.loc[local_ev.tags.map(relevant_barrier)]
            if len(special):special.plot(ax=ax,marker='x',color='#af321f',markersize=25)
            if ax is axs[1]:
                for b in special.itertuples():barriers.append({'GEOID':r.GEOID,'node_id':b.node_id,'source_tags':b.tags,'x_32618':b.geometry.x,'y_32618':b.geometry.y,'distance_to_pos_m':pos.distance(b.geometry)})
            ag.plot(ax=ax,markersize=25,facecolor='none',edgecolor='#b68539')
            old=nodegeom[int(r.original_nearest_node)];ax.scatter(old.x,old.y,c='#b1247e',marker='o',s=35,zorder=9)
            if pd.notna(r.selected_node):
                pt=nodegeom[int(r.selected_node)];ax.scatter(pt.x,pt.y,c='#145ea0',marker='s',s=30,zorder=10)
            if pd.notna(pr.proposed_node_DIAGNOSTIC_ONLY):
                pt=nodegeom[int(pr.proposed_node_DIAGNOSTIC_ONLY)];ax.scatter(pt.x,pt.y,facecolor='none',edgecolor='#ef8d08',s=100,linewidth=2,zorder=11)
            if manual_node is not None:
                pt=nodegeom[manual_node];ax.scatter(pt.x,pt.y,facecolor='none',edgecolor='#ef8d08',s=100,linewidth=2,zorder=11);ax.annotate('Individual review alternative',(pt.x,pt.y),xytext=(5,8),textcoords='offset points',fontsize=7)
            ax.scatter(pos.x,pos.y,c='black',marker='+',s=100,zorder=12)
            gpd.GeoSeries([pos.buffer(250).boundary],crs=32618).plot(ax=ax,color='#ca9e45',linewidth=1,linestyle='--')
            ax.set_xlim(extent.bounds[0],extent.bounds[2]);ax.set_ylim(extent.bounds[1],extent.bounds[3]);ax.set_aspect('equal');ax.tick_params(labelsize=7);ax.set_title(title,fontsize=10)
        legend=[Line2D([0],[0],color='#644b91',label='Selected/attempt component'),Line2D([0],[0],color='#b96d72',label='Excluded/held arcs'),Line2D([0],[0],marker='x',color='#af321f',linestyle='',label='Access/barrier tags'),Line2D([0],[0],marker='+',color='black',linestyle='',label='Conceptual origin'),Line2D([0],[0],marker='s',color='#145ea0',linestyle='',label='Assigned node'),Line2D([0],[0],marker='o',color='#b1247e',linestyle='',label='Original nearest'),Line2D([0],[0],marker='o',markerfacecolor='none',color='#ef8d08',linestyle='',label='Review alternative (not adopted)'),Line2D([0],[0],marker='*',color='#08783c',linestyle='',label='Routable property proxy')]
        fig.legend(handles=legend,loc='lower center',ncol=4,fontsize=8,bbox_to_anchor=(.5,.06))
        fig.suptitle(f'{r.GEOID} | {r.borough} | {int(r.E_TOTPOP):,} residents | SVI {r.RPL_THEMES:.4f}\n{cat}: {classes[cat]} | {r.NTAName}',fontsize=13)
        fig.text(.02,.015,'EPSG:32618 meters. Geometric proximity is not a connection. No origin, graph edge or candidate was changed.',fontsize=9)
        fig.subplots_adjust(top=.86,bottom=.19,wspace=.15);fig.savefig(OUT/'maps'/f'{r.GEOID}.png',dpi=145);plt.close(fig)
    detail=pd.DataFrame(rows);detail.to_csv(OUT/'tables/final_12_case_register.csv',index=False)
    detail[['GEOID','borough','E_TOTPOP','RPL_THEMES','cause_class','recommendation','recommended_action']].to_csv(OUT/'tables/tract_readiness_recommendations.csv',index=False)
    pd.DataFrame(extras).to_csv(OUT/'tables/through_street_origin_diagnostics_NOT_APPROVED.csv',index=False)
    pd.DataFrame(props).to_csv(OUT/'tables/exception_components_intersecting_properties.csv',index=False)
    pd.DataFrame(barriers).to_csv(OUT/'tables/map_access_barrier_evidence.csv',index=False)
    detail.groupby(['cause_class','borough']).agg(tracts=('GEOID','size'),population=('E_TOTPOP','sum')).reset_index().to_csv(OUT/'tables/unresolved_population_by_cause_and_borough.csv',index=False)
    gallery='<html><meta charset="utf-8"><title>Final pre-matrix exception review</title><style>body{font:16px system-ui;max-width:1350px;margin:30px auto;padding:0 20px}img{width:100%}table{border-collapse:collapse}td,th{padding:8px;border:1px solid #bbb}</style><h1>Final pre-matrix exception review</h1><p>Read-only review of the accepted October 25 baseline. All proposed changes require the approval indicated in the report. Coordinates: EPSG:32618.</p>'
    for r in detail.itertuples():
        gallery+=f'<h2>{r.GEOID} — {r.borough}, {int(r.E_TOTPOP):,} residents</h2><p><b>{html.escape(r.cause)}</b>: {html.escape(r.reason_no_approved_finite_route)}</p><p>{html.escape(r.recommendation)}: {html.escape(r.recommended_action)}</p><img src="maps/{r.GEOID}.png"><table><tr><th>Nearest routable property</th><th>Name</th><th>Geometric distance to property</th><th>To validated proxy</th></tr>'
        for rr in nearest.loc[nearest.GEOID.eq(r.GEOID)].itertuples():gallery+=f'<tr><td>{rr.park_property_id}</td><td>{html.escape(rr.name)}</td><td>{rr.pos_to_property_m_GEOMETRIC:.1f} m</td><td>{rr.pos_to_nearest_validated_proxy_m_GEOMETRIC:.1f} m</td></tr>'
        gallery+='</table>'
    (OUT/'map_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    print(detail[['GEOID','E_TOTPOP','cause_class','recommendation']].to_string(index=False));print(pd.DataFrame(extras).to_string(index=False))
if __name__=='__main__':main()
