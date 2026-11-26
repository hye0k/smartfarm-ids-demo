from pathlib import Path
import json
import numpy as np
import pandas as pd

PROFILES=json.loads(Path(__file__).with_name('input_profiles.json').read_text(encoding='utf-8'))
NETWORK=PROFILES['nids']['features']
CATEGORICAL=PROFILES['nids']['categorical']
BOOLEAN=['is_syn_only','Is_SYN_ACK','is_pure_ack','is_with_payload','FIN or RST','Bad_checksum','is_SYN_with_RST']
EXPECTED_SHA='7b9290057ee42e784da3c0d84b781815502c9205c74175c96374e71a5ffd98a0'


def clean_network(raw):
    out=raw[NETWORK].copy()
    for col in NETWORK:
        if col in CATEGORICAL:out[col]=out[col].astype('string').fillna('__MISSING__')
        else:
            value=out[col]
            if col in BOOLEAN:value=value.astype('string').str.lower().replace({'true':'1','false':'0'})
            value=pd.to_numeric(value,errors='coerce').astype(float)
            out[col]=value.mask(~np.isfinite(value)|(value<0))
    return out
