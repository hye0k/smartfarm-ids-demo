import json,tempfile,unittest
from pathlib import Path
import numpy as np,pandas as pd
from NIDS.two_stage_mlp import TwoStageMLP,FlagBitsPreprocessor
from archive.legacy_code.independent_ids.model_output import model_output
from NIDS.train_two_stage_mlp import select_source_only


class Detector:
    classes_=np.array([0,1])
    def predict_proba(self,x):
        s=x['score'].to_numpy();return np.column_stack([1-s,s])


class TypeModel:
    def __init__(self):self.rows=[]
    def predict_proba(self,x):
        self.rows.extend(x.index.tolist());return np.tile([.2,.8],(len(x),1))


class BaseTransform:
    def transform(self,x):return np.zeros((len(x),17))


class TwoStageTests(unittest.TestCase):
    def test_selection_rejects_exposed_test_or_lucky_seed(self):
        def candidate(n,f1):
            return {'experiment':n,'config':{'seed':42,'binary_sha256':'same','selected_epoch':1},'threshold':.42,'history':[{'epoch':1,'validation_loss':.4}],
                    'source_test_opened':False,'farm_opened':False,'evaluations':{'model_validation':{'type_macro_f1_all10':f1,'binary_scores_bitwise_identical':True}}}
        a,b=candidate(19,.58),candidate(21,.60)
        self.assertEqual(select_source_only([a,b])['experiment'],21)
        b['config']['seed']=43
        with self.assertRaises(ValueError):select_source_only([a,b])
        b['config']['seed']=42;b['source_test_opened']=True
        with self.assertRaises(ValueError):select_source_only([a,b])

    def test_flag_bits_are_observed_bits_and_reject_bad_masks(self):
        p=FlagBitsPreprocessor(BaseTransform())
        x=pd.DataFrame({'TCP_FLAGS':[18],'CLIENT_TCP_FLAGS':[2],'SERVER_TCP_FLAGS':[16]})
        transformed=p.transform(x)
        self.assertEqual(transformed.shape,(1,41))
        self.assertEqual(transformed[0,17:25].tolist(),[0,1,0,0,1,0,0,0])
        with self.assertRaises(ValueError):p.transform(x.assign(TCP_FLAGS=256))

    def test_gate_preserves_exact_scores_and_skips_normal(self):
        classifier=TypeModel();model=TwoStageMLP(Detector(),classifier,['ddos','xss'])
        x=pd.DataFrame({'score':[.1,.42,.9]})
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'class_mapping.json').write_text(json.dumps({'output_mode':'two_stage_frozen_binary_v1','classes':['Normal','ddos','xss']}))
            (root/'individual_decision_policy.json').write_text(json.dumps({'threshold':.42}))
            s,t=model_output(model,x,root)
        np.testing.assert_array_equal(s,x.score.to_numpy())
        self.assertEqual(t,[None,'xss','xss']);self.assertEqual(classifier.rows,[1,2])

    def test_joint_probabilities_use_conditional_type_scores(self):
        model=TwoStageMLP(Detector(),TypeModel(),['ddos','xss'])
        p=model.predict_proba(pd.DataFrame({'score':[.9]}))
        np.testing.assert_allclose(p,[[.1,.18,.72]])

    def test_predict_uses_binary_gate_not_joint_argmax(self):
        model=TwoStageMLP(Detector(),TypeModel(),['ddos','xss'])
        # At0.42, joint argmax is Normal (.58); the frozen detector says Attack.
        pred=model.predict(pd.DataFrame({'score':[.42]}))
        self.assertEqual(pred.tolist(),[2])
