import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from COMMON.backend.parallel_observation import channel, report, run, validate_report


def batch(modality='nids', status='ok', score=.8):
    return {'contract_version': 'output-fusion-v1', 'evaluation_id': modality + ':source',
            'split': 'demo', 'modality': modality, 'system_sha256': 'a' * 64,
            'records': [{'event_id': modality + ':1', 'observation_id': modality + ':obs',
                         'status': status, 'attack_score': score, 'attack_type': None}]}


def policy(threshold=.5):
    return {'threshold': threshold, 'source': 'fixture', 'target': 'unspecified',
            'window': 'unspecified', 'threshold_reference': 'fixture policy', 'system_sha256': 'a' * 64}


class ParallelObservationTests(unittest.TestCase):
    def test_different_events_are_retained_without_fusion(self):
        r = report([channel('nids', batch(), policy()), channel('hids', batch('hids', score=.2), policy())])
        self.assertEqual(r['pairing'], 'not_asserted')
        self.assertNotIn('combined_score', r)
        self.assertEqual([c['observations'][0]['individual_verdict'] for c in r['channels']], ['attack_suspected', 'no_attack_alarm'])

    def test_missing_one_does_not_suppress_other(self):
        r = report([channel('nids', batch(), policy()), channel('hids')])
        self.assertEqual(r['channels'][0]['state'], 'completed')
        self.assertEqual(r['channels'][1]['observations'], [])
        validate_report(r)
        r['combined_score'] = .5
        with self.assertRaises(ValueError):
            validate_report(r)

    def test_invalid_individual_policies_rejected(self):
        for t in [True, float('nan'), 2]:
            with self.assertRaises(ValueError):
                channel('nids', batch(), policy(t))
        p = policy(); p['system_sha256'] = 'b' * 64
        with self.assertRaises(ValueError):
            channel('nids', batch(), p)

    def test_error_record_and_duplicate_ids(self):
        c = channel('nids', batch(status='error', score=None), policy())
        self.assertEqual(c['observations'][0]['individual_verdict'], 'no_judgment')
        b = batch(); b['records'] *= 2
        with self.assertRaises(ValueError):
            channel('nids', b, policy())

    def test_wrong_modality_and_normal_type_rejected(self):
        with self.assertRaises(ValueError):
            channel('hids', batch(), policy())
        b = batch(score=.1); b['records'][0]['attack_type'] = 'ddos'
        with self.assertRaises(ValueError):
            channel('nids', b, policy())

    def test_parallel_failure_isolation_and_real_command_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            worker = root / 'worker.py'
            worker.write_text('import sys,time,json\nfrom pathlib import Path\np=Path(sys.argv[1]);p.with_suffix(".started").write_text("yes")\npeer=Path(sys.argv[3])\nend=time.monotonic()+5\nwhile not peer.exists() and time.monotonic()<end:time.sleep(.01)\nassert peer.exists(),"peer was not launched concurrently"\nPath(sys.argv[2]).write_text(p.read_text())\n', encoding='utf8')
            config = {}
            for m, other in [('nids', 'hids'), ('hids', 'nids')]:
                (root / (m + '.json')).write_text(json.dumps(batch(m)))
                config[m] = {'command': [sys.executable, str(worker), '{input}', '{output}', str(root / (other + '.started'))], 'input': m + '.json', 'policy': policy()}
            result = run(config, root)
            self.assertEqual([c['state'] for c in result['channels']], ['completed', 'completed'])
            config['hids']['command'] = [sys.executable, '-c', 'raise SystemExit(2)', '{input}', '{output}']
            result = run(config, root)
            self.assertEqual([c['state'] for c in result['channels']], ['completed', 'error'])

    def test_timeout_and_missing_output_are_errors(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / 'input.json').write_text('{}')
            for command, timeout in [(['-c', 'import time;time.sleep(2)'], .1), (['-c', 'pass'], 5)]:
                r = run({'nids': {'command': [sys.executable, *command, '{input}', '{output}'], 'input': 'input.json', 'policy': policy(), 'timeout_seconds': timeout}}, root)
                self.assertEqual(r['channels'][0]['state'], 'error')
                self.assertEqual(r['channels'][1]['state'], 'unavailable')


if __name__ == '__main__':
    unittest.main()
