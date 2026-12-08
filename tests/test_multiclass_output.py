import json
import numpy as np
import pandas as pd
import tempfile
import unittest
from pathlib import Path
from archive.legacy_code.independent_ids.model_output import model_output

class Predictor:
    def __init__(self, p): self.p=np.array(p);self.classes_=np.arange(self.p.shape[1])
    def predict_proba(self, x): return self.p

def check_multiclass_sum_and_type(tmp_path):
    (tmp_path/'class_mapping.json').write_text(json.dumps({'classes':['Normal','ddos','xss']}))
    (tmp_path/'individual_decision_policy.json').write_text(json.dumps({'threshold':.5}))
    s,t=model_output(Predictor([[.2,.3,.5],[.9,.05,.05]]),pd.DataFrame(index=range(2)),tmp_path)
    assert np.allclose(s,[.8,.1]) and t==['xss',None]

def check_undeclared_multiclass_rejected(tmp_path):
    with unittest.TestCase().assertRaisesRegex(ValueError,'requires class_mapping'):
        model_output(Predictor([[.2,.3,.5]]),pd.DataFrame(index=[0]),tmp_path)

def check_binary_unchanged(tmp_path):
    s,t=model_output(Predictor([[.2,.8]]),pd.DataFrame(index=[0]),tmp_path)
    assert s[0]==.8 and t==[None]

def check_bad_probabilities_rejected(tmp_path):
    with unittest.TestCase().assertRaisesRegex(ValueError,'Invalid model probabilities'):
        model_output(Predictor([[.5,.8]]),pd.DataFrame(index=[0]),tmp_path)

class ModelOutputTests(unittest.TestCase):
    def test_outputs(self):
        for check in [check_multiclass_sum_and_type,check_undeclared_multiclass_rejected,check_binary_unchanged,check_bad_probabilities_rejected]:
            with self.subTest(check=check.__name__), tempfile.TemporaryDirectory() as folder:
                check(Path(folder))
