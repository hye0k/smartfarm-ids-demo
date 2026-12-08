import copy,unittest
from COMMON.backend.fusion_selection import select_policy
from COMMON.backend.fusion_evaluation import evaluate_frozen_policy


class FrozenFusionEvaluation(unittest.TestCase):
    def setUp(self):
        self.val=[dict(pair_id='val'+str(i),nids_observation_id='vn'+str(i),hids_observation_id='vh'+str(i),
            split='validation',target_binary=y,nids_score=n,hids_score=h,
            nids_attack_detected=n>=.5,hids_attack_detected=h>=.5)
            for i,(y,n,h) in enumerate([(0,.1,.7),(0,.2,.6),(1,.9,.4),(1,.8,.3)])]
        self.provenance=dict(split='validation',kind='synthetic_fixture',pairing_verified=True,pairing_reference='fixture://val')
        self.selection=select_policy(self.val,self.provenance,None)
        self.test=copy.deepcopy(self.val)
        for i,r in enumerate(self.test):
            r.update(pair_id='test'+str(i),nids_observation_id='tn'+str(i),hids_observation_id='th'+str(i),split='test')
        self.provenance.update(split='test',pairing_reference='fixture://test',split_review_reference='fixture://split-not-real-data')

    def evaluate(self):
        return evaluate_frozen_policy(self.test,self.provenance,None,self.selection)

    def test_no_reselection_and_fixtures_never_establish_performance(self):
        before=copy.deepcopy(self.selection)
        result=self.evaluate()
        self.assertFalse(result['policy_reselected'])
        self.assertFalse(result['held_out_performance_established'])
        self.assertEqual(len(result['metrics']),5)
        self.assertEqual(result['disagreement']['rows'],4)
        self.assertEqual(self.selection,before)

    def test_validation_overlap_and_duplicate_inputs_rejected(self):
        for key in ['pair_id','nids_observation_id','hids_observation_id']:
            original=self.test[0][key];self.test[0][key]=self.val[0][key]
            with self.assertRaises(ValueError):self.evaluate()
            self.test[0][key]=original
        self.test[1]['hids_observation_id']=self.test[0]['hids_observation_id']
        with self.assertRaises(ValueError):self.evaluate()

    def test_no_test_tuning_or_fake_real_scope(self):
        self.provenance['split']='validation'
        with self.assertRaises(ValueError):self.evaluate()
        self.provenance.update(split='test',kind='real_paired')
        with self.assertRaises(ValueError):self.evaluate()

    def test_review_and_selection_manifest_required(self):
        del self.provenance['split_review_reference']
        with self.assertRaises(ValueError):self.evaluate()
        self.provenance['split_review_reference']='fixture://split'
        del self.selection['selection_manifest']
        with self.assertRaises(ValueError):self.evaluate()

    def test_missing_score_is_not_normal(self):
        self.test[0]['hids_score']=None
        with self.assertRaises(ValueError):self.evaluate()

    def test_no_normal_support_has_no_far(self):
        self.test=self.test[2:]
        result=self.evaluate()
        self.assertIsNone(result['metrics']['frozen_weighted_policy']['far'])
        self.assertEqual(result['metrics']['frozen_weighted_policy']['normal_support'],0)
