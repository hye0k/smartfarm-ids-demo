import copy,json,unittest
from pathlib import Path
from jsonschema.exceptions import ValidationError
from COMMON.backend.weighted_fusion import weighted_fuse,validate_policy
from COMMON.backend.fusion_selection import select_policy

ROOT=Path(__file__).resolve().parents[2]


class WeightedFusionTests(unittest.TestCase):
    def setUp(self):
        self.pred=json.loads((ROOT/'archive/examples/weighted_predictions_demo.json').read_text(encoding='utf-8'))
        self.policy=json.loads((ROOT/'archive/examples/weighted_policy_demo.json').read_text(encoding='utf-8'))
        self.pair=dict(verified=True,verification_reference='unit-test://pairing-fixture',
            event_id=self.pred[0]['event_id'],observation_ids={p['modality']:p['observation_id'] for p in self.pred})

    def test_weights_change_conflict_result_and_preserve_originals(self):
        before=copy.deepcopy(self.pred)
        self.policy['weights']=dict(nids=.75,hids=.25)
        r=weighted_fuse(self.pred,'same_event',self.policy,self.pair)
        self.assertAlmostEqual(r['combined_score'],.725)
        self.assertTrue(r['attack_detected']);self.assertTrue(r['binary_disagreement'])
        self.policy['weights']=dict(nids=.25,hids=.75)
        self.assertFalse(weighted_fuse(self.pred,'same_event',self.policy,self.pair)['attack_detected'])
        self.assertEqual(self.pred,before)

    def test_unpaired_is_not_scored_even_with_matching_ids(self):
        r=weighted_fuse(self.pred,'unpaired',self.policy,self.pair)
        self.assertEqual(r['abstention_reason'],'unpaired_records')
        self.assertIsNone(r['combined_score']);self.assertIsNone(r['attack_detected'])

    def test_same_event_requires_observation_pair_review(self):
        for proof in [None,dict(self.pair,verified=False),dict(self.pair,observation_ids={'nids':'wrong','hids':'wrong'})]:
            self.assertEqual(weighted_fuse(self.pred,'same_event',self.policy,proof)['abstention_reason'],'pairing_not_verified')

    def test_missing_or_failed_branch_abstains_instead_of_zero_padding(self):
        self.assertIsNone(weighted_fuse(self.pred[:1],'scenario_composition',self.policy)['attack_detected'])
        self.pred[1].update(status='unavailable',predicted_label=None,attack_detected=None,attack_score=None,
            class_probabilities={},error_code='missing_host')
        r=weighted_fuse(self.pred,'scenario_composition',self.policy)
        self.assertEqual(r['abstention_reason'],'missing_or_failed_branch')
        self.assertIsNone(r['binary_disagreement'])

    def test_invalid_weights_and_nonfinite_values_are_rejected(self):
        for weights in [dict(nids=.8,hids=.8),dict(nids=-.1,hids=1.1),dict(nids=float('nan'),hids=.5),dict(nids=True,hids=0.)]:
            p=dict(self.policy,weights=weights)
            with self.assertRaises((ValueError,ValidationError)):validate_policy(p)

    def test_cross_event_and_duplicate_modality_rejected(self):
        wrong=copy.deepcopy(self.pred);wrong[1]['event_id']='different'
        with self.assertRaises(ValueError):weighted_fuse(wrong,'scenario_composition',self.policy)
        with self.assertRaises(ValueError):weighted_fuse([self.pred[0],self.pred[0]],'scenario_composition',self.policy)

    def test_threshold_tie_is_positive(self):
        self.policy['threshold']=.55
        r=weighted_fuse(self.pred,'scenario_composition',self.policy)
        self.assertAlmostEqual(r['combined_score'],.55)
        self.assertTrue(r['attack_detected'])
        self.assertTrue(any('FICTIONAL' in x for x in r['limitations']))

    def test_combined_threshold_does_not_rewrite_branch_argmax(self):
        for p in self.pred:
            p.update(class_probabilities={'Normal':.4,'A':.3,'B':.3},predicted_label='Normal',
                     attack_score=.6,attack_detected=False)
        r=weighted_fuse(self.pred,'scenario_composition',self.policy)
        self.assertTrue(r['attack_detected']);self.assertFalse(r['binary_disagreement'])
        self.assertTrue(all(p['attack_detected'] is False for p in r['branch_predictions']))

    def test_selected_policy_locks_models_and_forbids_composed_evaluation(self):
        self.policy.update(status='validation_selected_not_tested',selection_reference='unit-test://selection',
            model_references={p['modality']:{k:p[k] for k in ['model_id','model_sha256']} for p in self.pred})
        self.assertEqual(weighted_fuse(self.pred,'scenario_composition',self.policy)['abstention_reason'],
                         'selected_policy_requires_real_pair')
        self.assertEqual(weighted_fuse(self.pred,'same_event',self.policy,self.pair)['status'],'scored')
        self.pred[1]['model_id']='changed-model'
        self.assertEqual(weighted_fuse(self.pred,'same_event',self.policy,self.pair)['abstention_reason'],
                         'model_reference_mismatch')


class WeightedSelectionTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(pair_id=str(i),nids_observation_id='n'+str(i),hids_observation_id='h'+str(i),
            split='validation',target_binary=y,nids_score=n,hids_score=h,
            nids_attack_detected=n>=.5,hids_attack_detected=h>=.5)
            for i,(y,n,h) in enumerate([(0,.1,.7),(0,.2,.6),(1,.9,.4),(1,.8,.3)])]
        self.provenance=dict(split='validation',kind='synthetic_fixture',pairing_verified=True,
                             pairing_reference='unit-test://synthetic-not-real-pair')

    def test_selection_keeps_all_baselines_and_is_demo_only_for_fixtures(self):
        r=select_policy(self.rows,self.provenance,None)
        self.assertEqual(len(r['trials']),15)
        self.assertEqual(r['policy']['status'],'demo_only')
        self.assertEqual(len(r['baselines']),4)
        self.assertFalse(r['held_out_performance_established'])
        self.assertFalse(r['calibration_fitted']);self.assertFalse(r['test_used'])

    def test_test_split_and_unreviewed_pairs_rejected(self):
        for p in [dict(self.provenance,split='test'),dict(self.provenance,pairing_verified=False)]:
            with self.assertRaises(ValueError):select_policy(self.rows,p,None)
        self.rows[0]['split']='test'
        with self.assertRaises(ValueError):select_policy(self.rows,self.provenance,None)

    def test_repeated_host_observation_cannot_inflate_support(self):
        self.rows[1]['hids_observation_id']=self.rows[0]['hids_observation_id']
        with self.assertRaises(ValueError):select_policy(self.rows,self.provenance,None)

    def test_missing_normal_support_and_invalid_scores_rejected(self):
        with self.assertRaises(ValueError):select_policy(self.rows[2:],self.provenance,None)
        self.rows[0]['nids_score']=float('nan')
        with self.assertRaises(ValueError):select_policy(self.rows,self.provenance,None)

    def test_real_selection_requires_model_lock(self):
        with self.assertRaises(ValueError):select_policy(self.rows,dict(self.provenance,kind='real_paired'),None)


if __name__=='__main__':unittest.main()
