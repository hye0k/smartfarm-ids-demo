import unittest
import pandas as pd,numpy as np
from archive.legacy_code.cross_dataset.network import transform,BASE,FEATURES,observable

class ZeekCandidateTests(unittest.TestCase):
    def fixture(self):
        return pd.DataFrame({'proto':['tcp'],'dst_port':[443],'duration':[2.],
            'src_bytes':[80.],'dst_bytes':[120.],'missed_bytes':[0.],
            'src_pkts':[2.],'dst_pkts':[3.],'src_ip_bytes':[160.],'dst_ip_bytes':[240.]})
    def test_bytes_are_separated_and_rates_recomputed(self):
        x=transform(self.fixture(),'ton').iloc[0]
        self.assertEqual(x.src_payload_bytes,80.)
        self.assertEqual(x.src_ip_bytes,160.)
        self.assertEqual(x.ip_bytes_per_second,200.)
        self.assertEqual(x.packets_per_second,2.5)
        self.assertEqual(x.mean_ip_packet_bytes,80.)
        self.assertEqual(x.dst_port_service,'web-tls')
    def test_same_known_measurements_produce_same_source_and_target_view(self):
        source=self.fixture();target=source.rename(columns={'proto':'Protocol','dst_port':'Des_port','duration':'Duration',
            'src_bytes':'Scr_bytes','dst_bytes':'Des_bytes','src_pkts':'Scr_pkts','dst_pkts':'Des_pkts','src_ip_bytes':'Scr_ip_bytes','dst_ip_bytes':'Des_ip_bytes'})
        pd.testing.assert_frame_equal(transform(source,'ton'),transform(target,'x'))
    def test_zero_duration_never_becomes_zero_rate(self):
        d=self.fixture();d['duration']=0.;x=transform(d,'ton').iloc[0]
        self.assertTrue(np.isnan(x.packets_per_second));self.assertTrue(np.isnan(x.ip_bytes_per_second))
        self.assertEqual(x.mean_ip_packet_bytes,80.)
    def test_missing_reverse_count_is_not_a_fabricated_zero(self):
        d=self.fixture();d['dst_pkts']='-';x=transform(d,'ton').iloc[0]
        self.assertTrue(np.isnan(x.packets_per_second));self.assertTrue(np.isnan(x.mean_ip_packet_bytes))
    def test_icmp_code_is_not_interpreted_as_a_service(self):
        d=self.fixture();d['proto']='icmp';d['dst_port']=80
        self.assertEqual(transform(d,'ton').dst_port_service.iloc[0],'icmp-not-a-port')
    def test_labels_and_ambiguous_flags_never_enter_candidate_inputs(self):
        d=self.fixture();d['label']=1;d['type']='attack';d['conn_state']='SF'
        x=transform(d,'ton');self.assertEqual(x.columns.tolist(),FEATURES)
        self.assertEqual(len(BASE),10);self.assertEqual(len(FEATURES),13)
    def test_absent_counters_do_not_make_a_valid_network_observation(self):
        d=self.fixture();d['src_pkts']='-'
        self.assertFalse(observable(transform(d,'ton')).iloc[0])
    def test_ip_counters_cannot_be_smaller_than_the_ip_headers(self):
        d=self.fixture();d['src_ip_bytes']=1
        self.assertFalse(observable(transform(d,'ton')).iloc[0])

if __name__=='__main__':unittest.main()
