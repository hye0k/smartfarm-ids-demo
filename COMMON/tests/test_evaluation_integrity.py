from pathlib import Path
import hashlib,tempfile,unittest
from COMMON.backend.data_integrity import verify_recorded_files

class EvaluationIntegrityTests(unittest.TestCase):
    def test_recorded_file_passes_and_mutation_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'heldout.parquet';p.write_bytes(b'original-data')
            m={'files':[{'path':'heldout.parquet','sha256':hashlib.sha256(p.read_bytes()).hexdigest()}]}
            verify_recorded_files(root,m,[p]);p.write_bytes(b'changed-data')
            with self.assertRaises(ValueError):verify_recorded_files(root,m,[p])
    def test_unrecorded_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'other.parquet';p.write_bytes(b'data')
            with self.assertRaises(ValueError):verify_recorded_files(Path(tmp),{'files':[]},[p])

if __name__=='__main__':unittest.main()
