import unittest
import pandas as pd
from fusion_lab.prepare_x_native_pairs import clean_network,choose_independent_rows,NETWORK


class NativePairPreparation(unittest.TestCase):
    def test_network_view_never_contains_host_alerts_targets_or_identifiers(self):
        forbidden={'class1','class2','class3','anomaly_alert','OSSEC_alert','OSSEC_alert_level','Scr_IP','Timestamp','Avg_user_time'}
        self.assertFalse(set(NETWORK)&forbidden)
        raw=pd.DataFrame({c:['1'] for c in NETWORK});raw['is_syn_only']='TRUE';raw['Des_bytes']='-'
        clean=clean_network(raw)
        self.assertEqual(clean.is_syn_only.iloc[0],1.)
        self.assertTrue(pd.isna(clean.Des_bytes.iloc[0]))

    def test_lowest_row_is_selected_without_looking_at_label(self):
        sig=pd.DataFrame({'bucket':[1,1,2,3],'resource':[5,5,6,7],'network':[8,9,10,11]})
        seen={k:set() for k in sig}
        self.assertEqual(choose_independent_rows([3,1,2,0],sig,seen,True).tolist(),[0,2,3])
        seen['resource']={6};seen['bucket']={3}
        self.assertEqual(choose_independent_rows([0,1,2,3],sig,seen,True).tolist(),[0])
