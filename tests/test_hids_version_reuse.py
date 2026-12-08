from pathlib import Path
import json,tempfile,unittest,joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from archive.legacy_code.cross_dataset.prepare import sha,write,PROTOCOL
from archive.legacy_code.cross_dataset.host import HOST_PROFILE,HOST_SOURCE
from archive.legacy_code.cross_dataset.migrate_hids import migrate

class HostVersionReuseTests(unittest.TestCase):
    def test_identical_host_training_files_preserve_model_bytes_and_prior_lineage(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);data=root/'data';run=root/'run';data.mkdir();run.mkdir()
            x=pd.DataFrame([{f:1. for f in HOST_PROFILE['features']}]*2);x.insert(0,'row_id',['a','b'])
            files=[]
            for part in ['train','model_validation']:
                for view,frame in [('inputs',x),('labels',pd.DataFrame({'row_id':['a','b'],'target_binary':[0,1]}))]:
                    p=data/f'{part}_{view}.parquet';frame.to_parquet(p,index=False);files.append({'file':p.name,'sha256':sha(p),'rows':2})
            old={'protocol_id':'external-train-x-eval-v4','source_dataset':HOST_SOURCE,'profile':HOST_PROFILE,'files':files}
            write(data/'legacy_v4_manifest.json',old);write(data/'manifest.json',{**old,'protocol_id':PROTOCOL})
            model=DummyClassifier(strategy='prior').fit(x[HOST_PROFILE['features']],[0,1]);joblib.dump(model,run/'pipeline.joblib');write(run/'training_config.json',{'fixture':True})
            import archive.legacy_code.cross_dataset.host as host
            p={'protocol_id':'external-train-x-eval-v4','modality':'hids','technical_check_only':False,
               'training_datasets':[HOST_SOURCE],'preprocessing_fit_datasets':[HOST_SOURCE],'individual_model_selection_datasets':[HOST_SOURCE],
               'target_used_for_model_fit':False,'target_used_for_model_selection':False,'feature_profile_id':HOST_PROFILE['feature_profile_id'],
               'feature_mapping_sha256':sha(Path(host.__file__)),'source_manifest_sha256':sha(data/'legacy_v4_manifest.json'),
               'artifact_sha256':sha(run/'pipeline.joblib'),'training_config_sha256':sha(run/'training_config.json')}
            write(run/'system_provenance.json',p);out=migrate(data,run,root/'new-run');new=json.loads((out/'system_provenance.json').read_text())
            self.assertEqual(sha(run/'pipeline.joblib'),sha(out/'pipeline.joblib'))
            self.assertEqual(new['source_manifest_sha256'],p['source_manifest_sha256'])
            self.assertEqual(new['protocol_id'],PROTOCOL)
            self.assertEqual(new['prior_provenance_sha256'],sha(run/'system_provenance.json'))
            from archive.legacy_code.independent_ids.reuse_hids import reuse
            from archive.legacy_code.independent_ids import PROTOCOL as INDEPENDENT_PROTOCOL
            import shutil
            v6data=root/'v6data';v6data.mkdir()
            for f in files:shutil.copyfile(data/f['file'],v6data/f['file'])
            shutil.copyfile(data/'legacy_v4_manifest.json',v6data/'legacy_v4_manifest.json')
            shutil.copyfile(data/'manifest.json',v6data/'previous_source_manifest_v5.json')
            write(v6data/'manifest.json',{**old,'protocol_id':INDEPENDENT_PROTOCOL})
            reused=reuse(v6data,out,root/'independent-run')
            self.assertEqual(sha(reused/'pipeline.joblib'),sha(run/'pipeline.joblib'))
            self.assertFalse(json.loads((reused/'system_provenance.json').read_text())['joint_evaluation_ready'])
            x.loc[0,HOST_PROFILE['features'][0]]=99;x.to_parquet(data/'train_inputs.parquet',index=False)
            with self.assertRaisesRegex(ValueError,'Changed source'):
                migrate(data,run,root/'bad')

if __name__=='__main__':unittest.main()
