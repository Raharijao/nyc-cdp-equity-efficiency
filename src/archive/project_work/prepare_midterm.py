from pathlib import Path
p=Path('src/analysis/focused_reachability.py').read_text()
p=p[:p.index('    # Every proxy retains only anchors')]
p=p.replace("['u','v','key','osmid','length','highway','foot','access'],'u < v'", "['u','v','key','osmid','length','highway','foot','access','bridge','tunnel','layer'],'u < v'")
a=p.index('    positive=');b=p.index('    way_policy={}',a)
p=p[:a]+'''    positive={'yes','designated','permissive'}
    def decide(ts,node=False):
        foot=ts.get('foot','').lower();access=ts.get('access','').lower()
        if node and ts.get('locked')=='yes':return 'EXCLUDE','locked_node'
        if foot in {'no','private'}:return 'EXCLUDE','explicit_foot_'+foot
        if foot and foot not in positive:return 'AMBIGUOUS_HOLD','pedestrian_specific_'+foot
        if access in {'no','private'} and foot not in positive:return 'EXCLUDE','general_access_'+access
        if ts.get('oneway:foot') not in [None,'no','0','false'] or any(k in ts for k in ['foot:forward','foot:backward']):return 'AMBIGUOUS_HOLD','directional_pedestrian_tags_require_resolution'
        conditional=any(k.startswith(('foot:','access:')) and k.endswith('conditional') for k in ts)
        if conditional:return 'KEEP_FLAG','conditional_without_unconditional_prohibition'
        if foot in positive:return ('KEEP_OVERRIDE' if access and access not in positive else 'KEEP'),'explicit_foot_'+foot
        if access in {'customers','destination'}:return 'KEEP_FLAG','general_access_'+access
        if access and access not in positive:return 'AMBIGUOUS_HOLD','unclassified_general_access_'+access
        if node and ts.get('barrier') in ['gate','lift_gate','swing_gate','kissing_gate','stile','turnstile']:
            return 'KEEP_FLAG','gate_without_explicit_prohibition_not_tagged_locked'
        if node and ts.get('barrier') in ['fence','wall','block','retaining_wall','hedge']:return 'AMBIGUOUS_HOLD','physical_barrier_passability_unverified'
        return 'KEEP','no_explicit_pedestrian_restriction'
''' +p[b:]
p=p.replace("else ('KEEP_OVERRIDE' if any(x[2] for x in results) else 'KEEP')", "else ('KEEP_FLAG' if any(x[0]=='KEEP_FLAG' for x in results) else ('KEEP_OVERRIDE' if any(x[2] for x in results) else 'KEEP'))")
p=p.replace("['EXCLUDE','AMBIGUOUS_HOLD']}","['EXCLUDE','AMBIGUOUS_HOLD','KEEP_FLAG']}")
p=p.replace("elif state!='EXCLUDE':state='AMBIGUOUS_HOLD'", "elif ns=='AMBIGUOUS_HOLD' and state!='EXCLUDE':state='AMBIGUOUS_HOLD'\n            elif ns=='KEEP_FLAG' and state in ['KEEP','KEEP_OVERRIDE']:state='KEEP_FLAG'")
p=p.replace("['KEEP','KEEP_OVERRIDE']", "['KEEP','KEEP_OVERRIDE','KEEP_FLAG']")
p=p.replace("    print('Restriction policy'", "    print('Primary restriction policy'")
p=p.replace('"""Focused provisional reachability investigation; no cleaning, source rebuild, or optimization."""','"""Approved midterm integration: derived primary routing view; frozen inputs untouched."""')
p+='''    from midterm_integration import integrate
    integrate(root,out,locals())
if __name__=='__main__':main()
'''
Path('src/analysis/build_midterm.py').write_text(p)
