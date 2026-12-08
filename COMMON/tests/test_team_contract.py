import copy,unittest
from COMMON.backend.output_fusion import digest
from archive.legacy_code.team_ids.fusion import run
from archive.legacy_code.team_ids.network import capability_x,PROFILE
from archive.legacy_code.independent_ids.inputs import build_spec,validate_spec
from COMMON.tests.test_output_fusion import evaluation_spec

def fixture(split='fusion_validation'):
    records=[{'event_id':split+str(i),'observation_id':'obs'+str(i),'status':'ok','attack_score':s,'attack_type':None} for i,s in enumerate([.1,.9])]
    batches=[{'contract_version':'output-fusion-v1','evaluation_id':'reserved','split':split,'modality':mod,'system_sha256':h*64,'records':copy.deepcopy(records)} for mod,h in [('nids','a'),('hids','b')]]
    truth={'evaluation_id':'reserved','split':split,'pairing_kind':'observed','pairing_reference':'publisher-linked rows audited separately','records':[{'event_id':r['event_id'],'y_true':i,'nids_observation_id':r['observation_id'],'hids_observation_id':r['observation_id']} for i,r in enumerate(records)]}
    pairing={'case_unit':'fixture publisher-linked observation','target_identifier_rule':'fixture host id','time_window_rule':'fixture declared window',
             'binary_label_definition':'fixture attack event versus normal','nids_aggregation':{'method':'identity','definition_reference':'fixture one record'},
             'hids_aggregation':{'method':'identity','definition_reference':'fixture one record'},'same_event_evidence_reference':'fixture only',
             'split_group_rule':'fixture disjoint execution','locked_before_fusion_selection':True,'missing_observation_policy':'abstain'}
    acceptance={'evaluation_id':'reserved','model_development_used_target':False,'pairing_spec':pairing,'evaluation_spec':evaluation_spec(),'source_target_separation_reference':'source hashes reviewed',**{b['modality']:{'system_sha256':b['system_sha256'],'adapter_sha256':'c'*64,'adapter_ready':True,'review_reference':'mapping review','required_input_coverage_reference':'per-feature audit','structurally_missing_required_features':[]} for b in batches}}
    return *batches,truth,acceptance

class TeamContractTests(unittest.TestCase):
    def test_arbitrary_hids_internal_model_not_required(self):
        values=fixture();policy=run('select',*values)
        self.assertEqual(policy['selection_split'],'fusion_validation')
        self.assertIn('adapter_acceptance_sha256',policy)
        result=run('test',*fixture('test'),policy)
        self.assertEqual(len(result['final_results']),2)
    def test_pending_adapter_cannot_select_weights(self):
        n,h,t,a=fixture();a['nids']['adapter_ready']=False
        with self.assertRaises(ValueError):run('select',n,h,t,a)
    def test_synthetic_cannot_select_weights(self):
        n,h,t,a=fixture();t['pairing_kind']='synthetic'
        with self.assertRaises(ValueError):run('select',n,h,t,a)
    def test_changed_adapter_rejects_final_test(self):
        policy=run('select',*fixture());n,h,t,a=fixture('test');a['hids']['adapter_sha256']='d'*64
        with self.assertRaises(ValueError):run('test',n,h,t,a,policy)
    def test_missing_pairing_or_individual_policy_prevents_selection(self):
        for key in ['pairing_spec','evaluation_spec']:
            n,h,t,a=fixture();del a[key]
            with self.assertRaises(Exception):run('select',n,h,t,a)
    def test_changed_case_aggregation_rejects_final_test(self):
        policy=run('select',*fixture());n,h,t,a=fixture('test');a['pairing_spec']['nids_aggregation']['method']='max'
        with self.assertRaisesRegex(ValueError,'acceptance changed'):run('test',n,h,t,a,policy)
    def test_nids_profile_and_x_gap(self):
        spec=build_spec(PROFILE,'nids');validate_spec(spec)
        self.assertEqual(spec['definitions']['DURATION_IN']['unit'],'ms')
        self.assertEqual(len(capability_x()['unsupported']),8)
        self.assertNotIn('nf-ton-iot-v2',spec['accepted_source_schemas'])
