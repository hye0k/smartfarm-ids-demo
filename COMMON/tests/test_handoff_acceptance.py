import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from COMMON.backend.handoff_acceptance import inspect_delivery
from COMMON.tests.test_parallel_observation import batch, policy


class HandoffAcceptanceTests(unittest.TestCase):
    def prepare(self, root):
        files = {'INPUTS.md': 'Documented input', 'requirements.txt': '# fixture only',
                 'individual_policy.json': json.dumps(policy()), 'model.bin': 'fixture-not-a-model'}
        for name, value in files.items():
            (root / name).write_text(value, encoding='utf-8')
        manifest = {'release_id': 'mock-hids', 'modality': 'hids', 'output_contract': 'output-fusion-v1',
                    'system_sha256': 'a' * 64,
                    'artifacts_sha256': {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in files},
                    'input_description': 'INPUTS.md', 'dependency_file': 'requirements.txt',
                    'run_command': ['python', 'predict.py', '--input', '{input}', '--out', '{output}'],
                    'score_definition': 'Mock attack-like score, not a probability',
                    'individual_threshold': .5, 'individual_policy_reference': 'individual_policy.json'}
        (root / 'manifest.json').write_text(json.dumps(manifest))
        (root / 'output.json').write_text(json.dumps(batch('hids')))
        return manifest

    def test_valid_delivery_is_static_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); self.prepare(root)
            result = inspect_delivery(root / 'manifest.json', root / 'output.json')
            self.assertEqual(result['files_verified'], 4)
            self.assertEqual(result['sample_records_verified'], 1)
            self.assertFalse(result['model_executed'])
            self.assertFalse(result['real_input_compatibility_verified'])

    def test_hash_change_and_policy_disagreement_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); manifest = self.prepare(root)
            (root / 'model.bin').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                inspect_delivery(root / 'manifest.json')
            manifest = self.prepare(root); manifest['individual_threshold'] = .7
            (root / 'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'thresholds differ'):
                inspect_delivery(root / 'manifest.json')

    def test_external_path_placeholder_and_bad_output_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ['../outside', 'C:/outside']:
                manifest = self.prepare(root); manifest['artifacts_sha256'] = {name: 'a' * 64}
                (root / 'manifest.json').write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    inspect_delivery(root / 'manifest.json')
            manifest = self.prepare(root); manifest['run_command'] = ['REPLACE_WITH_RUNTIME', '{input}', '{output}']
            (root / 'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'placeholders'):
                inspect_delivery(root / 'manifest.json')
            self.prepare(root)
            bad = batch('hids', status='unavailable', score=.8)
            (root / 'output.json').write_text(json.dumps(bad))
            with self.assertRaises(Exception):
                inspect_delivery(root / 'manifest.json', root / 'output.json')


if __name__ == '__main__':
    unittest.main()
