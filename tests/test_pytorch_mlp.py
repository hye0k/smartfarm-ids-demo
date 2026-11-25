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
        # Simulate a legacy saved wrapper before optional regularization existed.
        del predictor.dropout
        del predictor.batch_norm
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'model.joblib'; joblib.dump(pipeline,path)
            restored=joblib.load(path)
            np.testing.assert_allclose(before,restored.predict_proba(frame),atol=1e-7)
            self.assertEqual(restored.named_steps['model'].get_params()['dropout'],0.)
        with self.assertRaises(ValueError):pipeline.predict_proba(frame.drop(columns='IN_BYTES'))

    def test_regularized_model_learns_and_restores_in_eval_mode(self):
        x = torch.tensor([[-2.,-1.],[-1.,-2.],[1.,2.],[2.,1.]])
        y = torch.tensor([0,0,1,1])
        model = BasicMLP(2,2,(16,8),dropout=.1,batch_norm=True)
        optimizer = torch.optim.AdamW(model.parameters(),lr=.01)
        criterion = torch.nn.CrossEntropyLoss(label_smoothing=.05)
        for _ in range(60):
            model.train(); optimizer.zero_grad()
            loss = criterion(model(x),y); loss.backward(); optimizer.step()
        model.eval()
        with torch.inference_mode():
            expected = torch.softmax(model(x),dim=1).numpy()
        np.testing.assert_array_equal(expected.argmax(axis=1),y.numpy())
        running = {k:v.clone() for k,v in model.state_dict().items() if 'running_' in k}
        wrapped = TorchMLPPredictor(2,2,(16,8),dropout=.1,batch_norm=True).set_trained_weights(model.state_dict())
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'regularized.joblib'; joblib.dump(wrapped,path)
            restored=joblib.load(path)
            np.testing.assert_allclose(expected,restored.predict_proba(x.numpy()),atol=1e-7)
            np.testing.assert_array_equal(restored.predict_proba(x.numpy()),restored.predict_proba(x.numpy()))
            for k,v in running.items():
                torch.testing.assert_close(v,restored.model_.state_dict()[k])


if __name__=='__main__':unittest.main()
