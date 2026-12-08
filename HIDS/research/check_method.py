"""Tests against look-ahead leakage, excluded identifiers and the threshold budget."""
import numpy as np
import pandas as pd
from experiment import temporal_features, EQUIPMENT_FIELDS, ACTUATORS, HOST_FIELDS, threshold, metrics

f=pd.DataFrame({c:np.arange(100,dtype=float) for c in EQUIPMENT_FIELDS if c not in ACTUATORS})
for c in ACTUATORS:f[c]=['On' if i%7 else 'Off' for i in range(100)]
a=temporal_features(f);changed=f.copy()
for c in EQUIPMENT_FIELDS:
 if c not in ACTUATORS:changed.loc[70:,c]=999999
 else:changed.loc[70:,c]='changed'
pd.testing.assert_frame_equal(a.iloc[:70],temporal_features(changed).iloc[:70])
assert all(c not in HOST_FIELDS for c in ['PID','CMD','label','type'])
assert all(c not in a.columns for c in ['Class','Timestamp'])
assert a.iloc[30:].notna().all().all()
y=np.r_[np.zeros(100,dtype=int),np.ones(50,dtype=int)]
s=np.r_[np.linspace(0,.7,100),np.linspace(.3,1,50)]
t=threshold(y,s,.05);assert metrics(y,s,t)['far']<=.05
print('PASS past-only features, target/identifier exclusion, warmup and validation FAR budget')
