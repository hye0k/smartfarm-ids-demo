import copy,unittest
from COMMON.backend.output_fusion import paired,select,evaluate,final_result,check_batch
from COMMON.backend.ensemble_outputs import average


def evaluation_spec():
    return {'objective':'min_far_at_reference_recall','reference_modality':'nids',
            'individual_thresholds':{'nids':.42,'hids':.5},
            'individual_policy_references':{'nids':'fixture/source-validation-policy','hids':'fixture/source-validation-policy'},
            'recall_drop_tolerance':0.,'minimum_common_coverage':1.}


def example(split='fusion_validation',prefix='v'):
    records=[{'event_id':prefix+str(i),'observation_id':f'{prefix}{i}:nids','status':'ok','attack_score':s,'attack_type':None} for i,s in enumerate([.1,.8,.2,.9])]
    n={'contract_version':'output-fusion-v1','evaluation_id':'reviewed-pairs-1','split':split,'modality':'nids','system_sha256':'a'*64,'records':records}
    h=copy.deepcopy(n);h.update(modality='hids',system_sha256='b'*64)
    for r,s in zip(h['records'],[.2,.1,.3,.8]):r.update(observation_id=r['event_id']+':hids',attack_score=s)
    truth={'evaluation_id':n['evaluation_id'],'split':split,'pairing_reference':'fixture-only-not-real-evidence','evaluation_spec':evaluation_spec(),
           'records':[{'event_id':r['event_id'],'y_true':y,'nids_observation_id':r['observation_id'],'hids_observation_id':h['records'][i]['observation_id']} for i,(r,y) in enumerate(zip(records,[0,1,0,1]))]}
    return n,h,truth


class OutputFusionTests(unittest.TestCase):
    def test_optional_internal_average_fingerprint_is_stable_across_splits(self):
        n,h,t=example();other=copy.deepcopy(n);other['system_sha256']='c'*64
        v=average(n,other)
        n2,h2,t2=example('test','t');other2=copy.deepcopy(n2);other2['system_sha256']='c'*64
        self.assertEqual(v['system_sha256'],average(n2,other2)['system_sha256'])
    def test_optional_internal_average_does_not_fill_missing_with_normal(self):
        n,h,t=example();other=copy.deepcopy(n);other['records'][0].update(status='error',attack_score=None,attack_type=None)
        self.assertIsNone(average(n,other)['records'][0]['attack_score'])
    def test_one_final_weighted_verdict_not_or(self):
        n,h,t=example();a=n['records'][1];b=h['records'][1]
        out=final_result(a,b,.25,.5)
        self.assertFalse(out['attack_detected']);self.assertAlmostEqual(out['combined_score'],.275)
    def test_hids_internal_features_and_type_namespace_not_required(self):
        n,h,t=example();h['records'][0]['attack_type']='custom-independent-label';paired(n,h,t,'fusion_validation')
    def test_failed_input_abstains_even_zero_weight(self):
        n,h,t=example();h['records'][0].update(status='unavailable',attack_score=None)
        self.assertIsNone(final_result(n['records'][0],h['records'][0],1,.5)['attack_detected'])
    def test_paired_identity_and_duplicate_validation(self):
        for mutation in [lambda h:h['records'].append(copy.deepcopy(h['records'][0])),lambda h:h['records'][0].update(observation_id='wrong'),lambda h:h.update(evaluation_id='wrong')]:
            n,h,t=example();mutation(h)
            with self.assertRaises(ValueError):paired(n,h,t,'fusion_validation')
    def test_select_and_test_lock(self):
        p=select(*example());n,h,t=example('test','t');out=evaluate(n,h,t,p)
        self.assertEqual(len(out['final_results']),4);self.assertIn('or_reference',out['comparison'])
        h['system_sha256']='c'*64
        with self.assertRaises(ValueError):evaluate(n,h,t,p)
    def test_test_cannot_select(self):
        with self.assertRaises(ValueError):select(*example('test','t'))
    def test_overlapping_validation_test_rejected(self):
        p=select(*example())
        with self.assertRaises(ValueError):evaluate(*example('test','v'),p)
    def test_null_and_nonfinite_scores_rejected(self):
        for score in [None,float('nan'),float('inf'),-1,1.01]:
            n,h,t=example();h['records'][0]['attack_score']=score
            with self.assertRaises(Exception):check_batch(h)
    def test_no_implicit_individual_threshold(self):
        n,h,t=example();del t['evaluation_spec']
        with self.assertRaisesRegex(ValueError,'no implicit 0.5'):select(n,h,t)
    def test_standalone_comparison_uses_frozen_cutoff_not_point_five(self):
        p=select(*example());n,h,t=example('test','t');n['records'][1]['attack_score']=.45
        r=evaluate(n,h,t,p)
        self.assertEqual(r['comparison']['nids']['confusion_scored']['tp'],2)
        self.assertEqual(r['individual_thresholds']['nids'],.42)
    def test_lower_far_cannot_trade_away_reference_attack_recall(self):
        n,h,t=example();n['records'][0]['attack_score']=.6
        p=select(n,h,t)
        self.assertEqual(p['reference_metrics_common']['attack_recall_scored'],1.)
        chosen=next(c for c in p['candidates'] if c['weight_nids']==p['weight_nids'] and c['threshold']==p['threshold'])
        self.assertEqual(chosen['metrics']['attack_recall_scored'],1.)
        self.assertTrue(any(not c['satisfies_recall_constraint'] for c in p['candidates']))
    def test_insufficient_common_coverage_cannot_select_weights(self):
        n,h,t=example();h['records'][0].update(status='invalid_input',attack_score=None)
        with self.assertRaisesRegex(ValueError,'coverage'):select(n,h,t)
    def test_changed_evaluation_spec_rejected(self):
        p=select(*example());p['evaluation_spec']['individual_thresholds']['nids']=.9
        with self.assertRaisesRegex(ValueError,'specification changed'):evaluate(*example('test','t'),p)
    def test_selected_policy_does_not_alias_callers_mutable_specification(self):
        n,h,t=example();p=select(n,h,t);t['evaluation_spec']['individual_thresholds']['nids']=.9
        self.assertEqual(p['evaluation_spec']['individual_thresholds']['nids'],.42)
    def test_no_improvement_is_reported_honestly(self):
        p=select(*example())
        self.assertFalse(p['validation_operating_goal_met'])
        self.assertFalse(p['weighted_fusion_improvement_supported'])
    def test_real_fusion_benefit_in_fixture_requires_lower_far_and_preserved_recall(self):
        n,h,t=example();n['records'][0]['attack_score']=.6
        p=select(n,h,t)
        self.assertTrue(p['validation_operating_goal_met'])
        self.assertTrue(p['weighted_fusion_improvement_supported'])
        chosen=next(c for c in p['candidates'] if c['weight_nids']==p['weight_nids'] and c['threshold']==p['threshold'])
        self.assertLess(chosen['metrics']['far_scored'],p['reference_metrics_common']['far_scored'])
        self.assertGreaterEqual(chosen['metrics']['attack_recall_scored'],p['reference_metrics_common']['attack_recall_scored'])


if __name__=='__main__':unittest.main()
