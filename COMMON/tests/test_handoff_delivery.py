import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from archive.legacy_code.team_ids.check_handoff import check


class HandoffDeliveryTests(unittest.TestCase):
    def fixture(self,root):
        artifacts={}
        for name in ['INPUTS.md','requirements.txt','individual_policy.json','model.custom-format','predict_entrypoint']:
            p=root/name;p.write_text('{}' if name.endswith('.json') else 'fixture',encoding='utf-8')
            artifacts[name]=hashlib.sha256(p.read_bytes()).hexdigest()
        m={'release_id':'fixture-hids','modality':'hids','output_contract':'output-fusion-v1','system_sha256':'a'*64,
           'artifacts_sha256':artifacts,'input_description':'INPUTS.md','dependency_file':'requirements.txt',
           'individual_policy_reference':'individual_policy.json','individual_threshold':.37,'score_definition':'fixture binary score',
           'run_command':['any-runtime','predict_entrypoint','--input','{input}','--output','{output}']}
        exp=json.loads((Path(__file__).resolve().parents[2]/'COMMON/contracts/templates/handoff_expectations.json').read_text())
        records=[{'event_id':e['event_id'],'observation_id':e['event_id']+':host','status':e['expected_status'],
                  'attack_score':.3 if e['expected_status']=='ok' else None,'attack_type':None} for e in exp]
        o={'contract_version':'output-fusion-v1','evaluation_id':'smoke','split':'demo','modality':'hids','system_sha256':'a'*64,'records':records}
        return m,o,copy.deepcopy(o),exp
    def test_model_format_free_and_repeated_output_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.assertTrue(check(root,*self.fixture(root))['accepted_checks'])
    def test_changed_artifact_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,o,r,e=self.fixture(root);(root/'model.custom-format').write_text('changed')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):check(root,m,o,r,e)
    def test_missing_event_and_changed_scores_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,o,r,e=self.fixture(root);r['records'].pop()
            with self.assertRaisesRegex(ValueError,'fixture events'):check(root,m,o,r,e)
            r=copy.deepcopy(o);r['records'][0]['attack_score']=.5
            with self.assertRaisesRegex(ValueError,'score changed'):check(root,m,o,r,e)
    def test_wrong_status_or_system_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,o,r,e=self.fixture(root);o['system_sha256']='b'*64
            with self.assertRaisesRegex(ValueError,'fingerprint'):check(root,m,o,r,e)
            o['system_sha256']='a'*64;o['records'][1].update(status='ok',attack_score=.1)
            with self.assertRaisesRegex(ValueError,'fixture status'):check(root,m,o,r,e)
    def test_path_traversal_rejected_without_reading_outside_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,o,r,e=self.fixture(root);m['artifacts_sha256']['../outside']='0'*64
            with self.assertRaisesRegex(ValueError,'outside handoff'):check(root,m,o,r,e)
