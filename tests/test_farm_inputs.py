import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from archive.legacy_code.team_ids.farm_inputs import normalize_farm_tcp_flags, prepare_farm_inputs, FLAG_COLUMNS
from archive.legacy_code.team_ids.network import FEATURES
from archive.legacy_code.cross_dataset.prepare import sha
from archive.legacy_code.team_ids.evaluate_farm import evaluate


def frame(values):
    df = pd.DataFrame({f: np.ones(len(values)) for f in FEATURES})
    df['PROTOCOL'] = 6.
    for name in FLAG_COLUMNS: df[name] = values
    return df


class FakePipeline:
    classes_ = np.array([0, 1])

    def predict_proba(self, x):
        assert x.TCP_FLAGS.le(255).all()
        assert x.PROTOCOL.eq('6').all()
        return np.tile([.55, .45], (len(x), 1))


class FarmInputTests(unittest.TestCase):
    def test_boundaries_mask_and_original_preservation(self):
        raw = frame([0, 255, 262, 278, 285, 286, 287, 511]); original = raw.copy(deep=True)
        x, good, audit = normalize_farm_tcp_flags(raw)
        self.assertTrue(good.all())
        for name in FLAG_COLUMNS:
            self.assertEqual(x[name].tolist(), [0, 255, 6, 22, 29, 30, 31, 255])
        self.assertEqual(audit['normalized_rows'], 6)
        assert_frame_equal(raw, original)
        np.testing.assert_array_equal(x.TCP_FLAGS, x.CLIENT_TCP_FLAGS.astype(int) | x.SERVER_TCP_FLAGS.astype(int))

    def test_invalid_flags_cannot_become_valid_by_masking(self):
        x, good, audit = normalize_farm_tcp_flags(frame([-1, 512, 1.5, np.nan, np.inf, -np.inf]))
        self.assertFalse(good.any())
        self.assertTrue(x[FLAG_COLUMNS].isna().all().all())
        self.assertEqual(audit['invalid_flag_rows'], 6)

    def test_missing_structural_field_is_not_filled(self):
        with self.assertRaises(ValueError): prepare_farm_inputs(frame([2]).drop(columns='TCP_FLAGS'))

    def test_protocol_or_other_invalid_values_do_not_crash_or_score(self):
        raw = frame([278]*5)
        raw.loc[1, 'PROTOCOL'] = np.nan
        raw.loc[2, 'PROTOCOL'] = 6.5
        raw.loc[3, 'PROTOCOL'] = 256
        raw.loc[4, 'IN_BYTES'] = -1
        x, good, _ = prepare_farm_inputs(raw)
        self.assertEqual(good.tolist(), [True, False, False, False, False])
        self.assertEqual(x.loc[0, 'PROTOCOL'], '6')

    def test_evaluator_uses_frozen_policy_and_abstains_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = root/'run'; data = root/'data'; run.mkdir(); data.mkdir()
            (run/'pipeline.joblib').write_bytes(b'fixture, loader mocked')
            model_hash = sha(run/'pipeline.joblib')
            (run/'system_provenance.json').write_text(json.dumps({'protocol_id':'team-ids-v7','modality':'nids','model_input_features':FEATURES,'technical_check_only':False,'artifact_sha256':model_hash}))
            policy = {'threshold':.42,'model_sha256':model_hash}
            (run/'individual_decision_policy.json').write_text(json.dumps(policy))
            df = frame([278, 255, 512]); df['row_id']=['a','b','c']; df['target_binary']=[1,0,1]
            df.to_parquet(data/'farm_external.parquet', index=False)
            source_hash = sha(data/'farm_external.parquet')
            (data/'manifest.json').write_text(json.dumps({'file_sha256':source_hash}))
            with patch('archive.legacy_code.team_ids.evaluate_farm.joblib.load', return_value=FakePipeline()):
                result = evaluate(run, data, root/'out')
            self.assertEqual(result['threshold'], .42)
            self.assertEqual(result['metrics']['confusion_scored']['fp'], 1)  # .45 is attack at .42, not at .5.
            self.assertEqual(result['input_support'], {'ok':2,'invalid_input':1})
            self.assertEqual(source_hash, sha(data/'farm_external.parquet'))
            outputs = pd.read_parquet(root/'out/outputs.parquet')
            self.assertTrue(pd.isna(outputs.loc[2,'attack_score']))
            for bad_policy in [{}, {'threshold':True,'model_sha256':model_hash}, {'threshold':.42,'model_sha256':'wrong'}]:
                (run/'individual_decision_policy.json').write_text(json.dumps(bad_policy))
                with self.assertRaises(ValueError): evaluate(run, data, root/'rejected')
            (run/'individual_decision_policy.json').unlink()
            with self.assertRaises(ValueError): evaluate(run, data, root/'rejected')


if __name__ == '__main__': unittest.main()
