import tempfile,unittest
from pathlib import Path
import numpy as np
from archive.legacy_code.joint_ids.prepare import grouped_components,allocate_groups
from archive.legacy_code.joint_ids.common import write


class JointProtocol(unittest.TestCase):
    def test_time_and_resource_edges_are_transitive(self):
        g=grouped_components([1,1,2,3],[10,11,11,12])
        self.assertEqual(g[0],g[2]);self.assertNotEqual(g[0],g[3])

    def test_rare_dependent_class_is_not_split_to_fabricate_test_support(self):
        groups=np.array([1,1,2,3,4,5,6,7,8,9,10,11])
        labels=np.array(['rare','Normal']+['Normal']*10)
        first,support=allocate_groups(groups,labels);second,_=allocate_groups(groups,labels)
        self.assertEqual(first,second);self.assertEqual(support['rare'],1);self.assertEqual(first[1],0)



if __name__=='__main__':unittest.main()
