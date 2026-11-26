import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np,pandas as pd
from cross_dataset.prepare import x_network,normalized,prepare_source,FEATURES
from cross_dataset.fusion import validate_provenance,run
from cross_dataset.prepare import sha,write
from tests.test_output_fusion import example
from cross_dataset.train import train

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
        return {'protocol_id':'external-train-x-eval-v3','modality':'hids','technical_check_only':False,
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
        with self.assertRaisesRegex(ValueError,'not approved'):
            train(Path('does-not-exist'),'C','rf',Path('does-not-exist'))
    def test_reviewed_custom_hids_internal_model_not_restricted(self):
        validate_provenance(self.provenance(),{'modality':'hids'})
    def test_external_fusion_freezes_both_provenance_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);npv=root/'n-provenance.json';hpv=root/'h-provenance.json'
            for modality,path in [('nids',npv),('hids',hpv)]:
                p=self.provenance();p['modality']=modality;write(path,p)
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

if __name__=='__main__':unittest.main()
