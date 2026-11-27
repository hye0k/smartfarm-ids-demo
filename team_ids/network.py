"""Reviewed NF/Farm comparable flow inputs, not exact exporter equivalence."""
FEATURES=['PROTOCOL','IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS','DURATION_IN','DURATION_OUT','MAX_IP_PKT_LEN','TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS','TCP_WIN_MAX_IN','TCP_WIN_MAX_OUT']
PROFILE={'feature_profile_id':'nids-nf-farm-ip13-v1','features':FEATURES,'categorical':['PROTOCOL'],'log1p':[f for f in FEATURES if f!='PROTOCOL' and 'FLAGS' not in f]}
SOURCE='nf-ton-iot-v2'

def capability_x():
    possible=['PROTOCOL','IN_BYTES','IN_PKTS','OUT_BYTES','OUT_PKTS']
    return {'profile':PROFILE['feature_profile_id'],'conditionally_mappable':possible,
            'unsupported':[f for f in FEATURES if f not in possible],
            'input_adapter_ready':False,
            'reason':'X Duration is not directional duration; TCP booleans are not flag bitmasks. Windows and maximum IP packet length are unavailable. Do not pad absent fields.'}
