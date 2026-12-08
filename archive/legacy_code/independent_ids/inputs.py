"""Team-owned input contracts. Missing measurements are never fabricated zeros."""
from copy import deepcopy
import math,numpy as np,pandas as pd

def unit(name):
    if name in ['PROTOCOL','L7_PROTO','DST_PORT_SERVICE']:return 'category'
    if name.startswith('DURATION'):return 'ms'
    if 'FLAGS' in name:return 'tcp-bitmask'
    if name in ['MIN_TTL','MAX_TTL']:return 'hops'
    if 'WIN' in name:return 'raw-tcp-window'
    if 'BYTES' in name and not name.startswith('NUM_PKTS') or name in ['SHORTEST_FLOW_PKT','MAX_IP_PKT_LEN']:return 'bytes'
    if 'PKTS' in name:return 'packets'
    if name=='DNS_TTL_ANSWER':return 's'
    return 'code'

def build_spec(profile,modality):
    nf=modality=='nids'
    accepted=[profile['feature_profile_id']]+(['nf-ton-iot-v2'] if profile['feature_profile_id']=='nf-independent32-v1' else [])
    return {'input_contract':'team-input-v1','modality':modality,'feature_profile_id':profile['feature_profile_id'],
        'features':profile['features'],'categorical':profile['categorical'],'accepted_source_schemas':accepted,
        'definitions':{f:{'dtype':'category' if f in profile['categorical'] else 'number',
                          'unit':unit(f) if nf else ('percent' if any(w in f for w in ['user_time','system_time','iowait_time','ideal_time']) else 'requests/s' if any(w in f for w in ['rtps','wtps']) else 'tasks/s' if 'proc/s' in f.lower() else 'switches/s' if 'cswch' in f else 'load-average'),
                          'required_in_source_schema':True,'missing_value_policy':'reject'} for f in profile['features']},
        'validated_optional_missing_features':[],'missing_validation_reference':None,'max_imputed_features':0,'unit_conversions':{},
        'scope':'one exported bidirectional flow' if nf else 'one declared SAR 10-second aggregate',
        'source_only_ready':True,'target_compatibility':'pending_actual_paired_data'}

def validate_spec(spec):
    f=spec.get('features')
    if spec.get('input_contract')!='team-input-v1' or spec.get('modality') not in ['nids','hids'] or not isinstance(f,list) or not f or any(not isinstance(c,str) or not c for c in f) or len(set(f))!=len(f):raise ValueError('Invalid team input definition')
    if spec['modality']=='nids' and len(f)<10:raise ValueError('NIDS requires at least 10 logical input features')
    if not set(f).issubset(spec.get('definitions',{})) or not spec.get('accepted_source_schemas'):raise ValueError('Feature definitions/source schemas required')
    optional=set(spec.get('validated_optional_missing_features',[]))
    if not optional.issubset(f) or optional&set(spec.get('categorical',[])):raise ValueError('Optional missing must name numeric input features')
    if optional and not spec.get('missing_validation_reference'):raise ValueError('Source-only missing-value validation evidence required')
    if optional and not 1<=spec.get('max_imputed_features',0)<=len(optional):raise ValueError('Validated missing-value budget required')
    for name in f:
        d=spec['definitions'][name]
        if not d.get('unit') or d.get('required_in_source_schema') is not True:raise ValueError('Structural absence cannot be disguised as sporadic missingness')
        if d.get('dtype')!=('category' if name in spec.get('categorical',[]) else 'number'):raise ValueError('Feature dtype definition mismatch')
        if d.get('missing_value_policy') not in ['reject','source_train_imputer']:raise ValueError('No implicit zero-fill policy')
        if d['missing_value_policy']=='source_train_imputer' and name not in optional:raise ValueError('Imputation needs explicit feature approval/evidence')

def adapt(case,spec):
    validate_spec(spec)
    if case.get('input_contract')!='shared-case-v1' or not case.get('event_id'):raise ValueError('Shared case identity required')
    obs=case.get('observations',{}).get(spec['modality'])
    def failure(status,reason,fields=None):return {'status':status,'frame':None,'observation_id':None if obs is None else obs.get('observation_id'),
        'diagnostics':{'reason':reason,'fields':fields or []}}
    if obs is None:return failure('unavailable','observation_absent')
    if not obs.get('observation_id'):return failure('invalid_input','observation_identity_missing')
    if obs.get('source_schema') not in spec['accepted_source_schemas']:return failure('invalid_input','unsupported_source_schema')
    values=deepcopy(obs.get('values',{}))
    if obs['source_schema']=='nf-ton-iot-v2':
        from archive.legacy_code.independent_ids.nf import convert,FEATURES
        needed=set(FEATURES)-{'DST_PORT_SERVICE'}|{'L4_DST_PORT'}
        if not needed.issubset(values):return failure('invalid_input','structurally_unavailable_fields',sorted(needed-set(values)))
        values=convert(pd.DataFrame([values])).iloc[0].to_dict()
    missing=set(spec['features'])-set(values)
    if missing:return failure('invalid_input','structurally_unavailable_fields',sorted(missing))
    row={};imputed=[]
    for name in spec['features']:
        value=values[name];definition=spec['definitions'][name];expected=definition['unit'];provided=obs.get('units',{}).get(name,expected)
        if provided!=expected:
            rule=spec.get('unit_conversions',{}).get(name)
            allowed={('s','ms'):1000.,('ms','s'):.001}
            if not rule or rule.get('from')!=provided or rule.get('to')!=expected or (provided,expected) not in allowed or rule.get('factor')!=allowed[provided,expected]:return failure('invalid_input','unit_conversion_not_approved',[name])
            if value is not None:
                try:value=float(value)*rule['factor']
                except (ValueError,TypeError):return failure('invalid_input','invalid_value',[name])
        absent=value is None or value is pd.NA or isinstance(value,(float,np.floating)) and math.isnan(value) or isinstance(value,str) and value=='__MISSING__'
        if absent:
            if definition['missing_value_policy']!='source_train_imputer':return failure('invalid_input','required_value_missing',[name])
            row[name]=np.nan;imputed.append(name);continue
        if name in spec.get('categorical',[]):row[name]=str(value)
        else:
            try:value=float(value)
            except (ValueError,TypeError):return failure('invalid_input','invalid_value',[name])
            if not math.isfinite(value) or value<0:return failure('invalid_input','invalid_value',[name])
            row[name]=value
    if len(imputed)>spec.get('max_imputed_features',0):return failure('invalid_input','validated_missing_budget_exceeded',imputed)
    if spec['feature_profile_id']=='nf-independent32-v1' and row.get('IN_PKTS',0)+row.get('OUT_PKTS',0)<=0:return failure('invalid_input','no_observed_packets')
    return {'status':'ok','frame':pd.DataFrame([row],columns=spec['features']),'observation_id':obs['observation_id'],
        'diagnostics':{'reason':None,'source_train_imputer_features':imputed}}
