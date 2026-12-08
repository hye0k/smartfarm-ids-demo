"""A-only service behavior: aligned labels, held inputs, no B dependency."""
import unittest
import numpy as np
import pandas as pd
from NIDS.a_role.runtime import RoleANIDS


class Binary:
    def __init__(self, score): self.score = score
    def predict(self, matrix): return np.full(matrix.num_row(), self.score)


class Types:
    def __init__(self): self.calls = 0
    def predict(self, matrix):
        self.calls += 1
        return np.tile([.9] + [.0125] * 8, (matrix.num_row(), 1))


def model(score=.9, profile='nf'):
    m = RoleANIDS.__new__(RoleANIDS)
    m.features = ['PROTOCOL', 'IN_BYTES', 'IN_PKTS', 'OUT_BYTES', 'OUT_PKTS',
                  'DURATION_IN', 'DURATION_OUT', 'MAX_IP_PKT_LEN', 'TCP_FLAGS',
                  'CLIENT_TCP_FLAGS', 'SERVER_TCP_FLAGS', 'TCP_WIN_MAX_IN', 'TCP_WIN_MAX_OUT']
    m.profile = profile; m.threshold = .5
    m.classes = ['backdoor', 'ddos', 'dos', 'injection', 'mitm', 'password', 'ransomware', 'scanning', 'xss']
    m.a_order = list(reversed(range(9)))
    blocks = [dict(kind='onehot', columns=['PROTOCOL'], categories=['6']),
              dict(kind='numeric', columns=m.features[1:])]
    m.a_pre = {'binary': blocks, 'type': blocks}
    m.a_binary = Binary(score); m.a_type = Types()
    return m


class RoleATests(unittest.TestCase):
    def test_type_uses_A_with_canonical_class_alignment_without_B(self):
        m = model()
        row = {name: 6 if name == 'PROTOCOL' else 1 for name in m.features}
        result = m.predict_frame(pd.DataFrame([row])).iloc[0]
        self.assertEqual(result.attack_type, 'xss')
        self.assertEqual(result.attack_score, .9)
        self.assertFalse(hasattr(m, 'b_type'))

    def test_normal_never_calls_type_classifier(self):
        m = model(.2)
        row = {name: 6 if name == 'PROTOCOL' else 1 for name in m.features}
        self.assertIsNone(m.predict_frame(pd.DataFrame([row])).iloc[0].attack_type)
        self.assertEqual(m.a_type.calls, 0)

    def test_invalid_input_held_and_farm_high_flag_accepted_only_for_farm(self):
        m = model(profile='farm')
        row = {name: 6 if name == 'PROTOCOL' else 1 for name in m.features}
        row['TCP_FLAGS'] = 258
        self.assertEqual(m.predict_frame(pd.DataFrame([row])).iloc[0].status, 'ok')
        m.profile = 'nf'
        result = m.predict_frame(pd.DataFrame([row])).iloc[0]
        self.assertEqual(result.status, 'invalid_input')
        self.assertIsNone(result.attack_score)
        row['TCP_FLAGS'] = 2; row['IN_BYTES'] = True
        self.assertEqual(m.predict_frame(pd.DataFrame([row])).iloc[0].status, 'invalid_input')


if __name__ == '__main__': unittest.main()
