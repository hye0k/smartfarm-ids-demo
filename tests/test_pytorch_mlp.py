"""Optional PyTorch checks: learning, portability, and shared preprocessing."""
from pathlib import Path
import importlib.util
import tempfile
import unittest

import numpy as np
import pandas as pd

HAS_TORCH = importlib.util.find_spec('torch') is not None
if HAS_TORCH:
    import joblib
    import torch
    from sklearn.pipeline import Pipeline
    from nids.pytorch_mlp import BasicMLP, TorchMLPPredictor, make_preprocessor
    from nids.scripts.train_ip13 import build


@unittest.skipUnless(HAS_TORCH, 'Install nids/requirements-pytorch.txt for B model tests')
class PyTorchMLPTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(42)
        torch.set_num_threads(2)

    def test_toy_learning_reduces_loss(self):
        x = torch.tensor([[-2.,-1.],[-1.,-2.],[1.,2.],[2.,1.]])
        y = torch.tensor([0,0,1,1])
        model = BasicMLP(2,2)
        criterion = torch.nn.CrossEntropyLoss()
        initial = float(criterion(model(x),y).detach())
        optimizer = torch.optim.Adam(model.parameters(),lr=.01)
        for _ in range(60):
            loss = criterion(model(x),y)
            optimizer.zero_grad(); loss.backward(); optimizer.step()
        self.assertLess(float(criterion(model(x),y).detach()), initial/5)

    def test_preprocessing_matches_partner_and_does_not_refit_validation(self):
        features = ['PROTOCOL','IN_BYTES','IN_PKTS','TCP_FLAGS']
        train = pd.DataFrame({'PROTOCOL':[6,17,6], 'IN_BYTES':[20,200,np.nan],
            'IN_PKTS':[1,10,2], 'TCP_FLAGS':[2,16,18]})
        pre = make_preprocessor(features)
        reference = build('rf',features).named_steps['preprocess']
        np.testing.assert_allclose(pre.fit_transform(train),reference.fit_transform(train))
        mean_before = pre.named_transformers_['magnitude'].named_steps['scale'].mean_.copy()
        valid = train.iloc[[0]].copy(); valid['IN_BYTES']=1e12; valid['PROTOCOL']=255
        transformed = pre.transform(valid)
        self.assertTrue(np.isfinite(transformed).all())
        np.testing.assert_array_equal(mean_before,pre.named_transformers_['magnitude'].named_steps['scale'].mean_)

    def test_pipeline_roundtrip_and_missing_feature_rejection(self):
        frame = pd.DataFrame({'PROTOCOL':[6,17], 'IN_BYTES':[40.,200.], 'TCP_FLAGS':[2,16]})
        pre = make_preprocessor(list(frame)); x=pre.fit_transform(frame)
        model = BasicMLP(x.shape[1],3)
        predictor = TorchMLPPredictor(x.shape[1],3).set_trained_weights(model.state_dict())
        pipeline=Pipeline([('preprocess',pre),('model',predictor)])
        before=pipeline.predict_proba(frame)
        self.assertEqual(before.shape,(2,3))
        np.testing.assert_allclose(before.sum(axis=1),1,atol=1e-6)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'model.joblib'; joblib.dump(pipeline,path)
            np.testing.assert_allclose(before,joblib.load(path).predict_proba(frame),atol=1e-7)
        with self.assertRaises(ValueError):pipeline.predict_proba(frame.drop(columns='IN_BYTES'))


if __name__=='__main__':unittest.main()
