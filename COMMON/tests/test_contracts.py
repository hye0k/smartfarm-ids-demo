from pathlib import Path
import copy,json,unittest
from COMMON.backend.contract_runtime import validate,fuse,state_for,soft_vote
ROOT=Path(__file__).resolve().parents[2]

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((ROOT/'archive/examples/prediction.json').read_text(encoding='utf-8'))
    def normal(self,modality='hids'):
        p=copy.deepcopy(self.p);p.update(modality=modality,observation_id='host-1',predicted_label='Normal',class_probabilities={'Normal':0.9,'DDoS':0.1},attack_detected=False,attack_score=0.1)
        return p
    def test_fixture_valid(self):validate('prediction',self.p)
    def test_reject_score_mismatch(self):
        self.p['attack_score']=0.3
        with self.assertRaises(ValueError):validate('prediction',self.p)
    def test_reject_nonfinite(self):
        self.p['latency_ms']=float('nan')
        with self.assertRaises(ValueError):validate('prediction',self.p)
    def test_reject_nids_fault_claim(self):
        self.p.update(fault_detected=True,fault_score=0.9)
        with self.assertRaises(ValueError):validate('prediction',self.p)
    def test_missing_host_not_normal(self):
        r=fuse([self.normal('nids')],'same_event')
        self.assertIsNone(r['attack_detected']);self.assertEqual(r['state'],'insufficient_evidence')
    def test_missing_fault_not_false(self):
        r=fuse([self.p,self.normal()],'same_event')
        self.assertEqual(r['state'],'attack_suspected_fault_unknown')
    def test_unpaired_no_joint_verdict(self):
        r=fuse([self.p,self.normal()],'unpaired')
        self.assertFalse(r['fused']);self.assertIsNone(r['attack_detected'])
    def test_composed_disclosed(self):
        self.assertEqual(fuse([self.p],'scenario_composition')['integration_scope'],'composed_demo')
    def test_cross_event_rejected(self):
        h=self.normal();h['event_id']='another-event'
        with self.assertRaises(ValueError):fuse([self.p,h],'same_event')
    def test_target_leakage_rejected(self):
        p=json.loads((ROOT/'archive/examples/observation.json').read_text(encoding='utf-8'));p['features']['Attack']='DDoS'
        with self.assertRaises(ValueError):validate('observation',p)
    def test_four_states_require_two_evidence_types(self):
        self.assertEqual(state_for(True,True),'attack_and_fault_suspected')
        self.assertEqual(state_for(False,True),'fault_suspected')
        self.assertEqual(state_for(False,False),'normal_candidate')
        self.assertEqual(state_for(True,False),'attack_suspected')
    def test_score_alignment_by_label_and_tie_order(self):
        other=copy.deepcopy(self.p);other.update(algorithm='mlp',class_probabilities={'DDoS':0.1,'Normal':0.9},predicted_label='Normal',attack_score=0.1,attack_detected=False)
        self.assertEqual(soft_vote(self.p,other,['Normal','DDoS'])['predicted_label'],'Normal')
    def test_namespace_mismatch_rejected(self):
        other=copy.deepcopy(self.p);other['label_namespace']='another'
        with self.assertRaises(ValueError):soft_vote(self.p,other,['Normal','DDoS'])
    def test_mock_report_cannot_claim_metrics(self):
        r=json.loads((ROOT/'archive/examples/report.json').read_text(encoding='utf-8'))
        r['metrics']={'label_scope':'fictional','evaluated_count':1,'accuracy':1,'binary_macro_f1':1,'attack_recall':1,'far':None,'undefined_reasons':[]}
        with self.assertRaises(ValueError):validate('report',r)

if __name__=='__main__':unittest.main()
