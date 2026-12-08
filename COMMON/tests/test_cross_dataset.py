import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np,pandas as pd
from archive.legacy_code.cross_dataset.prepare import x_network,normalized,prepare_source,FEATURES
from archive.legacy_code.cross_dataset.fusion import validate_provenance,run
from archive.legacy_code.cross_dataset.prepare import sha,write,PROTOCOL
from archive.legacy_code.cross_dataset.host import windows,HOST_MAPPING,HOST_FEATURES
from archive.legacy_code.cross_dataset.event import infer,PROFILES
from archive.legacy_code.cross_dataset.network import FEATURES as NETWORK_FEATURES,PROFILE as NETWORK_PROFILE
from sklearn.dummy import DummyClassifier
import joblib
from archive.legacy_code.cross_dataset.export import export
from COMMON.tests.test_output_fusion import example
from archive.legacy_code.cross_dataset.train import train

class CrossDatasetTests(unittest.TestCase):
    def test_ip_bytes_not_double_counted_and_zero_ratio_missing(self):
        f=pd.DataFrame({'Protocol':['tcp','udp'],'Scr_pkts':[2,0],'Des_pkts':[1,0],
                        'Scr_ip_bytes':[100,0],'Des_ip_bytes':[50,0],'total_bytes':[9999,9999]})
        x=x_network(f)
        self.assertEqual(x.ip_bytes_total.tolist(),[150,0])
        self.assertAlmostEqual(x.packet_imbalance.iloc[0],1/3)
        self.assertTrue(np.isnan(x.packet_imbalance.iloc[1]))
    def test_invalid_numeric_is_not_an_invented_normal_zero(self):
        x=normalized(pd.DataFrame([[6,-1,2,float('inf'),0]],columns=FEATURES))
        self.assertTrue(x[['packets_total','packet_imbalance','ip_bytes_total']].isna().all().all())
    def test_source_feature_patterns_cannot_cross_development_splits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rows=[]
            for i in range(300):
                for duplicate in range(2):rows.append([f'nf:{i}:{duplicate}','Benign' if i%2==0 else 'attack',6,i+1,.2,100*i+1,.4,i%2])
            p=root/'nf.csv';pd.DataFrame(rows,columns=['row_id','attack_fine']+FEATURES+['target_binary']).to_csv(p,index=False)
            m=prepare_source(p,root/'out',train_cap=20,val_cap=10,chunk_size=47)
            a=pd.read_parquet(root/'out/train_labels.parquet');b=pd.read_parquet(root/'out/model_validation_labels.parquet')
            self.assertFalse(set(a.feature_hash)&set(b.feature_hash))
            self.assertEqual(m['source_rows_scanned'],600)
            self.assertNotIn('target_binary',pd.read_parquet(root/'out/train_inputs.parquet'))
    def provenance(self):
        return {'protocol_id':PROTOCOL,'modality':'hids','technical_check_only':False,
                'training_datasets':['approved-external-host'],'preprocessing_fit_datasets':['approved-external-host'],
                'individual_model_selection_datasets':['approved-external-host'],'target_used_for_model_fit':False,
                'target_used_for_model_selection':False,'feature_alignment_status':'approved_with_exporter_caveat','feature_mapping_sha256':'a'*64}
    def test_x_source_alias_and_target_fit_are_rejected(self):
        for alias in ['X-IIoTID','x_iiotid','x-joint-grouped-v2']:
            p=self.provenance();p['training_datasets']=[alias]
            with self.assertRaises(ValueError):validate_provenance(p,{'modality':'hids'})
        p=self.provenance();p['target_used_for_model_fit']=True
        with self.assertRaises(ValueError):validate_provenance(p,{'modality':'hids'})
    def test_unapproved_hids_alignment_and_smoke_model_rejected(self):
        for key,value in [('feature_alignment_status','pending'),('technical_check_only',True)]:
            p=self.provenance();p[key]=value
            with self.assertRaises(ValueError):validate_provenance(p,{'modality':'hids'})
    def test_external_hids_not_silently_replaced_by_x_training(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);write(root/'manifest.json',{'protocol_id':PROTOCOL,'source_dataset':'x-iiotid','target_data_used':True})
            with self.assertRaisesRegex(ValueError,'external source-only'):
                train(root,'C','rf',root/'out')
    def host_fixture(self):
        d=pd.DataFrame({'timestamp':pd.date_range('2026-01-01',periods=10,freq='s').astype(str),'interval':1,'Hash':'program-a','MalwareFamily':'Benign','cpu-load[0].cpu':'all'})
        for _,col,_,_,_ in HOST_MAPPING:d[col]=2.0
        d['cpu-load[0].guest']=1.;d['cpu-load[0].irq']=3.;d['cpu-load[0].soft']=4.
        return d
    def test_complete_sar_window_preserves_seconds_and_cpu_semantics(self):
        d=self.host_fixture();x,q=windows(d)
        self.assertEqual(len(x),1)
        self.assertEqual(x.Avg_user_time.iloc[0],3.)
        self.assertEqual(x.Avg_system_time.iloc[0],9.)
        self.assertEqual(x.Std_system_time.iloc[0],0.)
        self.assertEqual(len(HOST_FEATURES),18)
        self.assertFalse(any('nice' in c or 'mem' in c for c in HOST_FEATURES))
    def test_sar_missing_second_cannot_be_filled_with_other_program(self):
        d=self.host_fixture();d.loc[9,'Hash']='different-program';x,q=windows(d)
        self.assertTrue(x.empty)
        self.assertEqual(q['incomplete_or_noncontiguous_buckets_excluded'],2)
    def test_sar_unknown_and_duplicate_executions_not_invented(self):
        d=self.host_fixture();unknown=d.copy();unknown['Hash']='unknown';unknown['MalwareFamily']='Unknown'
        x,q=windows(pd.concat([d,d.iloc[[0]],unknown],ignore_index=True))
        self.assertTrue(x.empty)
        self.assertEqual(q['unknown_label_rows_excluded'],10)
        self.assertEqual(q['duplicate_timestamp_hashes_excluded'],1)
    def test_reviewed_custom_hids_internal_model_not_restricted(self):
        validate_provenance(self.provenance(),{'modality':'hids'})
    def test_one_case_two_models_weighted_verdict_and_missing_host_abstention(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);policy={'contract_version':'output-fusion-v1','evaluation_id':'external-x:fixture','selection_split':'fusion_validation','test_used_for_selection':False,'validation_event_ids':[], 'weight_nids':.75,'threshold':.6}
            case={'input_contract':'paired-case-v1','event_id':'fixture:1','evaluation_id':policy['evaluation_id'],'split':'test'}
            for modality,constant in [('nids',1),('hids',0)]:
                d=root/modality;d.mkdir();profile,features=PROFILES[modality]
                x=pd.DataFrame([{f:1. for f in features}]*2)
                if modality=='nids':
                    x['ip_protocol']='tcp';x['dst_port_service']='web';x['src_ip_bytes']=64.;x['dst_ip_bytes']=64.
                model=DummyClassifier(strategy='constant',constant=constant).fit(x,[0,1]);joblib.dump(model,d/'pipeline.joblib');write(d/'training_config.json',{'fixture':True})
                pr=self.provenance();pr.update(modality=modality,feature_profile_id=profile,model_input_features=features,artifact_sha256=sha(d/'pipeline.joblib'),training_config_sha256=sha(d/'training_config.json'))
                write(d/'system_provenance.json',pr);policy[modality+'_system_sha256']=sha(d/'system_provenance.json')
                case[modality]={'observation_id':modality+':1','feature_profile_id':profile,'features':x.iloc[0].to_dict()}
            result=infer(case,root/'nids',root/'hids',policy)
            self.assertEqual(result['combined_score'],.75);self.assertTrue(result['attack_detected'])
            case['hids']=None
            self.assertEqual(infer(case,root/'nids',root/'hids',policy)['final_label'],'insufficient_evidence')
            case['evaluation_id']='different-release'
            with self.assertRaisesRegex(ValueError,'Different paired'):
                infer(case,root/'nids',root/'hids',policy)
    def test_external_fusion_freezes_both_provenance_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);npv=root/'n-provenance.json';hpv=root/'h-provenance.json'
            for modality,path in [('nids',npv),('hids',hpv)]:
                p=self.provenance();p['modality']=modality
                if modality=='nids':p.update(feature_profile_id=NETWORK_PROFILE['feature_profile_id'],model_input_features=NETWORK_FEATURES)
                write(path,p)
            def batches(split,prefix):
                n,h,t=example(split,prefix)
                for b in [n,h,t]:b['evaluation_id']='external-x:fixture-not-real-performance'
                n['system_sha256']=sha(npv);h['system_sha256']=sha(hpv)
                paths=[root/f'{prefix}-{name}.json' for name in ['n','h','t']]
                for path,value in zip(paths,[n,h,t]):write(path,value)
                return paths
            v=batches('fusion_validation','v');test=batches('test','t');policy=root/'policy.json'
            run('select',*v,npv,hpv,policy)
            run('test',*test,npv,hpv,root/'result.json',policy)
            p=json.loads(hpv.read_text());p['notes']='changed-after-selection';write(hpv,p)
            with self.assertRaisesRegex(ValueError,'provenance hash mismatch'):
                run('test',*test,npv,hpv,root/'should-not-exist.json',policy)
    def test_final_nids_cannot_revert_to_five_features(self):
        p=self.provenance();p.update(modality='nids',feature_profile_id=NETWORK_PROFILE['feature_profile_id'],model_input_features=NETWORK_FEATURES[:5])
        with self.assertRaisesRegex(ValueError,'at least 10'):
            validate_provenance(p,{'modality':'nids'})
    def test_export_reads_no_truth_and_preserves_invalid_observation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);data=root/'target';run=root/'model';(data/'fusion_validation/inputs').mkdir(parents=True);run.mkdir()
            row={f:1. for f in NETWORK_FEATURES};row.update(ip_protocol='tcp',dst_port_service='web',src_ip_bytes=64.,dst_ip_bytes=64.)
            x=pd.DataFrame([row,row]);x.insert(0,'pair_id',['xjoint:1','xjoint:2']);x.loc[1,'src_packets']=np.nan
            path=data/'fusion_validation/inputs/nids.parquet';x.to_parquet(path,index=False)
            write(data/'manifest.json',{'protocol_id':PROTOCOL,'model_training_permitted':False,'profiles':{'nids':NETWORK_PROFILE},'files':[{'file':'fusion_validation/inputs/nids.parquet','sha256':sha(path)}]})
            model=DummyClassifier(strategy='prior').fit(pd.DataFrame([row,row]),[0,1]);joblib.dump(model,run/'pipeline.joblib');write(run/'training_config.json',{'fixture':True})
            p=self.provenance();p.update(modality='nids',feature_profile_id=NETWORK_PROFILE['feature_profile_id'],model_input_features=NETWORK_FEATURES,artifact_sha256=sha(run/'pipeline.joblib'),training_config_sha256=sha(run/'training_config.json'));write(run/'system_provenance.json',p)
            export(data,run,'fusion_validation',root/'output.json');r=json.loads((root/'output.json').read_text())['records']
            self.assertEqual([v['status'] for v in r],['ok','invalid_input']);self.assertIsNone(r[1]['attack_score'])

if __name__=='__main__':unittest.main()
