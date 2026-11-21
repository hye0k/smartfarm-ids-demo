"""Host-only inference. No fault or sensor-health claim."""
import time
import numpy as np
import pandas as pd
from train_host import clean

class HIDSAdapter:
    def __init__(self,pipeline,manifest,feature_contract):
        self.pipeline=pipeline;self.manifest=manifest;self.contract=feature_contract
        self.features=feature_contract['features'];self.classes=manifest['class_order']
        if manifest['feature_profile_id']!=feature_contract['feature_profile_id']:raise ValueError('Profile mismatch')
        if self.classes[0]!='Normal':raise ValueError('Normal must be first')
    def predict_batch(self,observations):
        result=[]
        for obs in observations:
            start=time.monotonic()
            r=dict(contract_version='0.1.0',run_id=obs['run_id'],event_id=obs['event_id'],observation_id=obs['observation_id'],
                modality='hids',status='invalid_input',model_id=self.manifest['model_id'],model_version=self.manifest['model_version'],
                algorithm=self.manifest['algorithm'],model_sha256=self.manifest['artifact_sha256'],feature_profile_id=self.contract['feature_profile_id'],
                label_namespace='x_iiotid',normal_label='Normal',predicted_label=None,class_probabilities={},attack_detected=None,attack_score=None,
                fault_detected=None,fault_score=None,score_semantics='uncalibrated_model_probability',evidence=[],latency_ms=0,
                limitations=self.contract['limitations'],error_code='INVALID_FEATURES')
            if obs['modality']!='hids' or obs['feature_profile_id']!=self.contract['feature_profile_id'] or set(obs['features'])!=set(self.features):
                r['latency_ms']=(time.monotonic()-start)*1000;result.append(r);continue
            try:
                for value in obs['features'].values():
                    if value is not None and (not isinstance(value,(int,float)) or isinstance(value,bool) or not np.isfinite(value)):raise ValueError('Finite number/null required')
                matrix=clean(pd.DataFrame([obs['features']],columns=self.features),self.features)
                p=self.pipeline.predict_proba(matrix)[0]
                if len(p)!=len(self.classes) or not np.isfinite(p).all() or not np.isclose(p.sum(),1):raise RuntimeError('Bad model output')
                label=self.classes[int(p.argmax())]
                r.update(status='ok',predicted_label=label,class_probabilities=dict(zip(self.classes,p.tolist())),attack_detected=label!='Normal',attack_score=float(1-p[0]),error_code=None)
            except ValueError:pass
            except Exception:r.update(status='error',error_code='MODEL_INFERENCE_FAILED')
            r['latency_ms']=(time.monotonic()-start)*1000;result.append(r)
        return result
