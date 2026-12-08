import copy,tempfile,unittest,json
from pathlib import Path
import numpy as np
from archive.legacy_code.independent_ids.inputs import build_spec,adapt,validate_spec
from archive.legacy_code.independent_ids.nf import PROFILE,FEATURES
from archive.legacy_code.independent_ids.assess_adapters import assess
from archive.legacy_code.independent_ids.capability import x_capability
from archive.legacy_code.independent_ids.fusion import validate_handoff

class IndependentInputTests(unittest.TestCase):
    def setUp(self):
        self.spec=build_spec(PROFILE,'nids')
        values={f:0. for f in FEATURES};values.update(PROTOCOL='6',L7_PROTO='7',DST_PORT_SERVICE='web',IN_PKTS=1,IN_BYTES=64)
        self.case={'input_contract':'shared-case-v1','event_id':'e1','pairing_kind':'observed','pairing_reference':'fixture only',
            'observations':{'nids':{'source_schema':PROFILE['feature_profile_id'],'observation_id':'n1','values':values}}}
    def test_rich_features_and_real_zeros_are_preserved(self):
        r=adapt(self.case,self.spec);self.assertEqual(r['status'],'ok');self.assertEqual(len(r['frame'].columns),32);self.assertEqual(r['frame'].OUT_BYTES.iloc[0],0)
        self.assertIn('TCP_WIN_MAX_IN',r['frame']);self.assertIn('RETRANSMITTED_IN_PKTS',r['frame'])
    def test_structural_absence_is_not_zero_or_median_padding(self):
        del self.case['observations']['nids']['values']['TCP_FLAGS'];r=adapt(self.case,self.spec)
        self.assertEqual(r['status'],'invalid_input');self.assertEqual(r['diagnostics']['reason'],'structurally_unavailable_fields')
    def test_sporadic_missing_rejected_by_default(self):
        self.case['observations']['nids']['values']['DURATION_IN']=None
        self.assertEqual(adapt(self.case,self.spec)['status'],'invalid_input')
    def enable_missing(self):
        self.spec['validated_optional_missing_features']=['DURATION_IN'];self.spec['missing_validation_reference']='source-only missingness experiment fixture'
        self.spec['max_imputed_features']=1;self.spec['definitions']['DURATION_IN']['missing_value_policy']='source_train_imputer'
    def test_validated_sporadic_missing_keeps_nan_for_saved_training_imputer(self):
        self.enable_missing();self.case['observations']['nids']['values']['DURATION_IN']=None;r=adapt(self.case,self.spec)
        self.assertEqual(r['status'],'ok');self.assertTrue(np.isnan(r['frame'].DURATION_IN.iloc[0]))
    def test_entirely_unavailable_feature_blocks_dataset_acceptance(self):
        self.enable_missing();self.case['observations']['nids']['values']['DURATION_IN']=None;r=assess([self.case],self.spec)
        self.assertFalse(r['input_adapter_ready']);self.assertIn('DURATION_IN',r['all_missing_features'])
    def test_imputation_without_evidence_is_rejected(self):
        self.enable_missing();self.spec['missing_validation_reference']=None
        with self.assertRaisesRegex(ValueError,'evidence'):validate_spec(self.spec)
    def test_no_implicit_zero_fill_policy(self):
        self.spec['definitions']['DURATION_IN']['missing_value_policy']='zero'
        with self.assertRaisesRegex(ValueError,'zero-fill'):validate_spec(self.spec)
    def test_units_need_explicit_approved_conversion(self):
        self.case['observations']['nids']['units']={'DURATION_IN':'s'};self.case['observations']['nids']['values']['DURATION_IN']=2.
        self.assertEqual(adapt(self.case,self.spec)['status'],'invalid_input')
        self.spec['unit_conversions']['DURATION_IN']={'from':'s','to':'ms','factor':1000.}
        self.assertEqual(adapt(self.case,self.spec)['frame'].DURATION_IN.iloc[0],2000.)
    def test_current_x_is_not_an_nf32_input(self):
        self.case['observations']['nids']['source_schema']='x-iiotid'
        self.assertEqual(adapt(self.case,self.spec)['status'],'invalid_input');self.assertFalse(x_capability()['joint_evaluation_ready'])
    def test_synthetic_cases_cannot_be_accepted_as_observed_evaluation(self):
        self.case['pairing_kind']='synthetic';self.assertFalse(assess([self.case],self.spec)['input_adapter_ready'])
    def test_final_gate_rejects_pending_adapter_and_synthetic_pairing(self):
        from archive.legacy_code.independent_ids import PROTOCOL
        p={'protocol_id':PROTOCOL,'modality':'nids','technical_check_only':False,'model_input_features':FEATURES}
        batch={'modality':'nids','evaluation_id':'fixture'}
        with self.assertRaisesRegex(ValueError,'Observed pairing'):validate_handoff(p,self.spec,{'evaluation_id':'fixture','pairing_kind':'synthetic'},batch)
        with self.assertRaisesRegex(ValueError,'not approved'):validate_handoff(p,self.spec,{'evaluation_id':'fixture','pairing_kind':'observed','pairing_verification_reference':'fixture','input_adapter_ready':False},batch)

if __name__=='__main__':unittest.main()
