"""Adapter for trusted team-produced sklearn pipelines and contract v0.1.0."""
import hashlib,time
import numpy as np
import pandas as pd
from lock_profile import clean

class NIDSAdapter:
    def __init__(self,pipeline,manifest,feature_contract):
        self.pipeline=pipeline;self.manifest=manifest;self.contract=feature_contract
        self.features=feature_contract['features'];self.classes=manifest['class_order']
        if manifest['feature_profile_id']!=feature_contract['feature_profile_id']:raise ValueError('Profile mismatch')
        if self.classes[0]!='Normal':raise ValueError('Normal must be first')
    def predict_batch(self,observations):
        outputs=[]
        for obs in observations:
            start=time.monotonic()
            result=dict(contract_version='0.1.0',run_id=obs['run_id'],event_id=obs['event_id'],
                observation_id=obs['observation_id'],modality='nids',status='invalid_input',
                model_id=self.manifest['model_id'],model_version=self.manifest['model_version'],
                algorithm=self.manifest['algorithm'],model_sha256=self.manifest['artifact_sha256'],
                feature_profile_id=self.contract['feature_profile_id'],label_namespace='nf_ton_iot_v2',normal_label='Normal',
                predicted_label=None,class_probabilities={},attack_detected=None,attack_score=None,
                fault_detected=None,fault_score=None,score_semantics='uncalibrated_model_probability',
                evidence=[],latency_ms=0.0,limitations=list(self.contract['research_limitations']),error_code='INVALID_FEATURES')
            if obs['modality']!='nids' or obs['feature_profile_id']!=self.contract['feature_profile_id'] or set(obs['features'])!=set(self.features):
                result['latency_ms']=(time.monotonic()-start)*1000;outputs.append(result);continue
            try:
                matrix=pd.DataFrame([obs['features']],columns=self.features)
                # Non-finite transport numbers are malformed JSON, not real missing values.
                for v in obs['features'].values():
                    if v is not None and (not isinstance(v,(int,float)) or isinstance(v,bool) or not np.isfinite(v)):
                        raise ValueError('Expected finite numeric values or null')
                matrix,_=clean(matrix,features=self.features)
                prob=self.pipeline.predict_proba(matrix)[0]
                if len(prob)!=len(self.classes) or not np.isfinite(prob).all() or not np.isclose(prob.sum(),1):
                    raise RuntimeError('Invalid model probabilities')
                label=self.classes[int(prob.argmax())]
                result.update(status='ok',predicted_label=label,class_probabilities=dict(zip(self.classes,prob.tolist())),
                    attack_detected=label!='Normal',attack_score=float(1-prob[0]),error_code=None,
                    evidence=[dict(kind='observation',feature='IN_PKTS',value=obs['features']['IN_PKTS'],
                        description='Observed directional packet count; not a causal/local importance explanation')])
            except ValueError:
                pass
            except Exception:
                result.update(status='error',error_code='MODEL_INFERENCE_FAILED')
            result['latency_ms']=(time.monotonic()-start)*1000;outputs.append(result)
        return outputs
