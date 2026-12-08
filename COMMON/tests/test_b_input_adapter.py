import json,tempfile,unittest
from pathlib import Path
import pandas as pd
from NIDS.b_role.input_adapter import read_input,predict_input
from archive.legacy_code.independent_ids.inputs import build_spec
from archive.legacy_code.team_ids.network import FEATURES,PROFILE
from COMMON.backend.output_fusion import check_batch


class Model:
    def __init__(self):self.features=FEATURES;self.spec=build_spec(PROFILE,'nids');self.system_sha256='a'*64;self.received=None
    def predict_frame(self,frame):
        self.received=frame.copy()
        return pd.DataFrame({'status':['ok']*len(frame),'attack_score':[.9]*len(frame),'attack_type':['ddos']*len(frame)})


def values():return {f:'6' if f=='PROTOCOL' else '1' for f in FEATURES}
def case(event='one'):
    return {'input_contract':'shared-case-v1','event_id':event,'observations':{'nids':{
        'observation_id':'flow:'+event,'source_schema':PROFILE['feature_profile_id'],'values':values()}}}


class InputAdapterTests(unittest.TestCase):
    def test_csv_ignores_labels_and_preserves_ids(self):
        m=Model();row=values();row.update(row_id='source:1',Label='1',Attack='ddos')
        batch,report=predict_input(pd.DataFrame([row]),m,confirm_csv_units=True)
        check_batch(batch);self.assertEqual(batch['records'][0]['event_id'],'source:1')
        self.assertEqual(m.received.columns.tolist(),FEATURES);self.assertFalse(report['pairing_with_HIDS_verified'])

    def test_explicit_alias_seconds_and_protocol_conversion(self):
        m=Model();row=values();row['input_bytes']=row.pop('IN_BYTES');row['PROTOCOL']='UDP';row['DURATION_IN']='1.25'
        batch,report=predict_input(pd.DataFrame([row]),m,column_map={'input_bytes':'IN_BYTES'},units={'DURATION_IN':'s'},confirm_csv_units=True)
        check_batch(batch);self.assertEqual(m.received.PROTOCOL.iloc[0],17);self.assertEqual(m.received.DURATION_IN.iloc[0],1250)
        self.assertEqual(report['records'][0]['converted_seconds_to_ms'],['DURATION_IN'])

    def test_missing_eight_features_not_zero_filled(self):
        m=Model();row={f:values()[f] for f in FEATURES[:5]}
        batch,report=predict_input(pd.DataFrame([row]),m,confirm_csv_units=True)
        check_batch(batch);self.assertEqual(len(report['records'][0]['missing_features']),8)
        self.assertIsNone(m.received);self.assertEqual(batch['records'][0]['status'],'invalid_input')
        self.assertIsNone(batch['records'][0]['attack_score']);self.assertFalse(report['zero_filling'])

    def test_csv_units_need_confirmation_or_complete_declaration(self):
        m=Model();batch,report=predict_input(pd.DataFrame([values()]),m)
        self.assertEqual(report['scored'],0);self.assertIsNone(m.received)
        declared={f:m.spec['definitions'][f]['unit'] for f in FEATURES}
        batch,_=predict_input(pd.DataFrame([values()]),m,units=declared);check_batch(batch)
        self.assertEqual(batch['records'][0]['status'],'ok')

    def test_shared_case_missing_observation_and_wrong_schema(self):
        absent=case('absent');absent['observations']={}
        bad=case('schema');bad['observations']['nids']['source_schema']='unverified-x-schema'
        batch,_=predict_input([absent,bad],Model());check_batch(batch)
        self.assertEqual([r['status'] for r in batch['records']],['unavailable','invalid_input'])

    def test_wrong_unit_or_boolean_does_not_reach_model(self):
        a=case('unit');a['observations']['nids']['units']={'IN_BYTES':'KB'}
        b=case('boolean');b['observations']['nids']['values']['IN_PKTS']=True
        m=Model();batch,_=predict_input([a,b],m);check_batch(batch)
        self.assertTrue(all(r['status']=='invalid_input' for r in batch['records']));self.assertIsNone(m.received)

    def test_generated_ids_are_only_preview_identifiers(self):
        batch,report=predict_input(pd.DataFrame([values(),values()]),Model(),confirm_csv_units=True)
        check_batch(batch);self.assertTrue(all(r['generated_event_id'] for r in report['records']))
        self.assertFalse(report['pairing_with_HIDS_verified'])

    def test_duplicate_ids_and_column_collisions_rejected(self):
        with self.assertRaises(ValueError):predict_input([case(),case()],Model())
        row=values();row['alias']=1
        with self.assertRaises(ValueError):predict_input(pd.DataFrame([row]),Model(),column_map={'alias':'IN_BYTES'})
        with self.assertRaises(ValueError):predict_input(pd.DataFrame([row]),Model(),column_map={'Label':'IN_BYTES'})

    def test_csv_json_jsonl_reading_and_pcap_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);csv=root/'input.csv';pd.DataFrame([values()]).to_csv(csv,index=False)
            self.assertIsInstance(read_input(csv),pd.DataFrame)
            j=root/'case.json';j.write_text(json.dumps(case()),encoding='utf-8');self.assertEqual(read_input(j)['event_id'],'one')
            jl=root/'case.jsonl';jl.write_text(json.dumps(case())+'\n',encoding='utf-8');self.assertEqual(len(read_input(jl)),1)
            csv.write_text('IN_BYTES,IN_BYTES\n1,2\n',encoding='utf-8')
            with self.assertRaises(ValueError):read_input(csv)
            with self.assertRaises(ValueError):read_input(root/'traffic.pcap')

    def test_invalid_observation_id_and_empty_value_keep_nulls(self):
        a=case('id');a['observations']['nids']['observation_id']=12
        b=case('empty');b['observations']['nids']['values']['OUT_PKTS']=''
        batch,_=predict_input([a,b],Model());check_batch(batch)
        self.assertTrue(all(r['status']=='invalid_input' and r['attack_score'] is None for r in batch['records']))


if __name__=='__main__':unittest.main()
