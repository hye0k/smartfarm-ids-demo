import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np,pandas as pd
from NIDS.b_role.inference import apply_policy,collect_evidence,validate_policy,run_batch
from NIDS.b_role.review import type_metrics
from archive.legacy_code.independent_ids.inputs import build_spec
from archive.legacy_code.team_ids.network import PROFILE,FEATURES


class Detector:
    classes_=np.array([0,1])
    def predict_proba(self,x):
        s=x['IN_BYTES'].to_numpy(float)/100
        return np.column_stack([1-s,s])


class TypeModel:
    def __init__(self):self.rows=[]
    def predict_proba(self,x):
        self.rows.extend(x.index.tolist());return np.tile([.6,.4],(len(x),1))


class Pipe:
    def __init__(self):self.detector=Detector();self.type_classifier=TypeModel();self.class_names=['ddos','xss']


def policy(root):
    (root/'pipeline.joblib').write_bytes(b'fixture-only')
    (root/'individual_decision_policy.json').write_text(json.dumps({'threshold':.42}))
    return dict(policy_version='B-type-abstention-v1',source_model_sha256=hashlib.sha256(b'fixture-only').hexdigest(),selection_split='model_validation',target_used_for_selection=False,attack_threshold=.42,minimum_type_score=.85,minimum_type_margin=.2,allowed_types=['ddos','xss'])


class BRolePolicyTests(unittest.TestCase):
    def test_unknown_type_preserves_attack_alarm_and_stage2_gate(self):
        p=Pipe();x=pd.DataFrame({'IN_BYTES':[10,80]});e=collect_evidence(p,x)
        types,reasons,named=apply_policy(e,dict(allowed_types=['ddos','xss'],minimum_type_score=.85,minimum_type_margin=.2))
        self.assertEqual(types.tolist(),[None,None]);self.assertEqual(e['flagged'].tolist(),[False,True])
        np.testing.assert_array_equal(e['attack_score'],[.1,.8]);self.assertEqual(p.type_classifier.rows,[1])
        self.assertEqual(reasons.tolist(),['no_attack_alarm','type_score_insufficient'])

    def test_unknown_false_alarm_not_relabelled_normal(self):
        labels=pd.DataFrame({'attack_fine':['Normal','ddos'],'target_binary':[0,1]})
        e={'flagged':np.array([True,False]),'candidate':np.array(['ddos',None],dtype=object),'maximum':np.array([.6,np.nan]),'margin':np.array([.2,np.nan])}
        r=type_metrics(labels,e,dict(allowed_types=['ddos'],minimum_type_score=.9,minimum_type_margin=.2))
        self.assertEqual(r['binary']['confusion_scored']['fp'],1)
        self.assertEqual(r['binary']['confusion_scored']['fn'],1)
        self.assertEqual(r['types_unknown'],1)

    def test_policy_cannot_change_model_or_binary_cutoff(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=policy(root);validate_policy(p,root,['ddos','xss'])
            with self.assertRaises(ValueError):validate_policy({**p,'attack_threshold':.5},root,['ddos','xss'])
            with self.assertRaises(ValueError):validate_policy({**p,'source_model_sha256':'0'*64},root,['ddos','xss'])

    def test_contract_accepts_unknown_attack_and_rejects_invalid_protocol(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=policy(root);spec=build_spec(PROFILE,'nids');pipe=Pipe()
            values={k:1 for k in FEATURES};values.update(PROTOCOL='6',IN_BYTES=80)
            case={'event_id':'unknown','input_contract':'shared-case-v1','observations':{'nids':{'observation_id':'N1','source_schema':PROFILE['feature_profile_id'],'values':values}}}
            bad=json.loads(json.dumps(case));bad['event_id']='bad';bad['observations']['nids']['values']['PROTOCOL']='invalid'
            with patch('NIDS.b_role.inference.load_team',return_value=(spec,pipe,'1'*64)):
                batch,diag=run_batch([case,bad],root,p,'test-demo')
            self.assertEqual(batch['records'][0]['status'],'ok');self.assertEqual(batch['records'][0]['attack_score'],.8)
            self.assertIsNone(batch['records'][0]['attack_type']);self.assertTrue(diag['records'][0]['binary_attack_detected'])
            self.assertEqual(batch['records'][1]['status'],'invalid_input');self.assertIsNone(batch['records'][1]['attack_score'])
