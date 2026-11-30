"""Declared CSV/shared-case input -> observed NF/Farm13 values, never zero filling."""
from pathlib import Path
import csv,hashlib,json
import numpy as np
import pandas as pd

PROTOCOL_NAMES={'tcp':6,'udp':17,'icmp':1,'igmp':2,'icmpv6':58}


def read_input(path):
    path=Path(path)
    if path.suffix.lower() not in ['.csv','.json','.jsonl']:
        raise ValueError('Use CSV, shared-case JSON or JSONL; PCAP needs prior flow extraction')
    if path.suffix.lower()=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:header=next(csv.reader(f),[])
        if len(set(header))!=len(header):raise ValueError('Duplicate CSV column names')
        frame=pd.read_csv(path,dtype=str,keep_default_na=False,encoding='utf-8-sig')
        if frame.columns.duplicated().any():raise ValueError('Duplicate CSV column names')
        return frame
    text=path.read_text(encoding='utf-8-sig')
    if path.suffix.lower()=='.jsonl':return [json.loads(line) for line in text.splitlines() if line.strip()]
    if path.suffix.lower()=='.json':return json.loads(text)
    raise ValueError('Use CSV, shared-case JSON or JSONL; PCAP needs prior flow extraction')


def predict_input(payload,model,evaluation_id='external-input',split='demo',column_map=None,
                  units=None,confirm_csv_units=False,adapter_source_sha256=None):
    """Return a common output batch plus a separate conversion report.

    column_map maps source names to canonical feature names. For CSV, explicitly
    confirm unspecified units or provide units for every feature. IDs generated
    for preview are not evidence of same-event pairing with HIDS.
    """
    if split not in ['demo','fusion_validation','test'] or not isinstance(evaluation_id,str) or not evaluation_id:
        raise ValueError('Valid evaluation ID and split required')
    column_map=column_map or {};units=units or {};features=model.features
    if not isinstance(column_map,dict) or not isinstance(units,dict):raise ValueError('Mappings and units must be objects')
    if any(not isinstance(k,str) or not isinstance(v,str) for k,v in column_map.items()):raise ValueError('Column mapping names must be strings')
    if any(k.lower() in {'label','attack','target','target_binary','attack_fine','category','class','y'} for k in column_map):
        raise ValueError('Target/label columns cannot become input features')
    if not set(column_map.values()).issubset(features):raise ValueError('Column mapping targets must be NIDS features')
    rows=[];is_csv=isinstance(payload,pd.DataFrame)
    if is_csv:
        if payload.columns.duplicated().any():raise ValueError('Duplicate input columns')
        if not set(column_map).issubset(payload.columns):raise ValueError('Mapped source columns absent')
        frame=payload.rename(columns=column_map)
        if frame.columns.duplicated().any():raise ValueError('Column mapping collision')
        has_ids='event_id' in frame or 'row_id' in frame
        for i,row in enumerate(frame.to_dict('records')):
            event=row.get('event_id',row.get('row_id',f'nids-preview:{i}'))
            rows.append(dict(event_id=event,observation_id=row.get('observation_id',f'nids-flow:{i}'),
                values=row,units=units,status='ok',reason=None,generated_id=not has_ids,
                units_confirmed=confirm_csv_units or set(features).issubset(units)))
    else:
        cases=[payload] if isinstance(payload,dict) else payload
        if not isinstance(cases,list):raise ValueError('JSON must be a shared-case object or list')
        for case in cases:
            if not isinstance(case,dict) or case.get('input_contract')!='shared-case-v1':raise ValueError('Use shared-case-v1 JSON')
            obs=case.get('observations',{}).get('nids')
            if obs is not None and not isinstance(obs,dict):raise ValueError('NIDS observation must be an object')
            schema=None if obs is None else obs.get('source_schema')
            good_schema=schema in model.spec['accepted_source_schemas'] or schema=='nf-ton-iot-v2'
            values={} if obs is None else obs.get('values',{})
            if not isinstance(values,dict):raise ValueError('Observation values must be an object')
            if obs is not None and not isinstance(obs.get('units',{}),dict):raise ValueError('Observation units must be an object')
            rows.append(dict(event_id=case.get('event_id'),observation_id=None if obs is None else obs.get('observation_id'),
                values=values,units={} if obs is None else obs.get('units',{}),
                status='unavailable' if obs is None else 'ok' if good_schema else 'invalid_input',
                reason='observation_absent' if obs is None else None if good_schema else 'unsupported_source_schema',
                generated_id=False,units_confirmed=True))
    ids=[row['event_id'] for row in rows]
    if not ids or any(not isinstance(v,str) or not v for v in ids) or len(set(ids))!=len(ids):
        raise ValueError('Unique nonempty event IDs required')
    records=[];diagnostics=[];frames=[];positions=[]
    for i,row in enumerate(rows):
        status=row['status'];reason=row['reason'];missing=[];converted=[];values={}
        if status=='ok':
            missing=[f for f in features if f not in row['values']]
            if missing:status='invalid_input';reason='structurally_unavailable_features'
            elif not isinstance(row['observation_id'],str) or not row['observation_id']:status='invalid_input';reason='observation_identity_missing'
            elif not row['units_confirmed']:status='invalid_input';reason='confirm_csv_units_or_declare_all_units'
            else:
                for f in features:
                    value=row['values'][f];expected=model.spec['definitions'][f]['unit'];provided=row['units'].get(f,expected)
                    if value is None or isinstance(value,(bool,np.bool_)) or isinstance(value,str) and not value.strip():
                        status='invalid_input';reason='required_value_missing_or_boolean';missing.append(f);break
                    if f=='PROTOCOL' and isinstance(value,str):value=PROTOCOL_NAMES.get(value.strip().lower(),value)
                    if provided!=expected:
                        if f in ['DURATION_IN','DURATION_OUT'] and (provided,expected)==('s','ms'):
                            try:value=float(value)*1000
                            except (TypeError,ValueError):status='invalid_input';reason='invalid_duration';break
                            converted.append(f)
                        else:status='invalid_input';reason='unsupported_unit_conversion';missing.append(f);break
                    values[f]=value
        if status=='ok':frames.append(values);positions.append(i)
        observation=row['observation_id'] if isinstance(row['observation_id'],str) and row['observation_id'] else 'nids:unavailable:'+row['event_id']
        records.append(dict(event_id=row['event_id'],observation_id=observation,
            status=status,attack_score=None,attack_type=None))
        diagnostics.append(dict(event_id=row['event_id'],reason=reason,missing_features=missing,
            converted_seconds_to_ms=converted,generated_event_id=row['generated_id']))
    if frames:
        prediction=model.predict_frame(pd.DataFrame(frames,columns=features))
        for i,result in zip(positions,prediction.to_dict('records')):
            records[i].update(result)
            if result['status']!='ok':diagnostics[i]['reason']='invalid_value_or_model_error'
    source=adapter_source_sha256 or hashlib.sha256(Path(__file__).read_text(encoding='utf-8').encode()).hexdigest()
    identity=dict(model_system_sha256=model.system_sha256,adapter_source_sha256=source,
        column_map=column_map,units=units,confirm_csv_units=confirm_csv_units)
    fingerprint=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
    batch=dict(contract_version='output-fusion-v1',evaluation_id=evaluation_id,split=split,modality='nids',system_sha256=fingerprint,records=records)
    json.dumps(batch,allow_nan=False)
    report=dict(rows=len(records),scored=sum(r['status']=='ok' for r in records),records=diagnostics,
        pairing_with_HIDS_verified=False,zero_filling=False,
        note='IDs alone do not prove same-event pairing. Missing source features require actual observations, not imputation.')
    return batch,report
