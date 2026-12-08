import unittest
import numpy as np
import pandas as pd
import torch
from nids.b_role.type_ensemble import TypeEnsemble,run_batch
from archive.legacy_code.independent_ids.inputs import build_spec
from archive.legacy_code.team_ids.network import PROFILE,FEATURES


class Binary:
    def __init__(self,score):self.score=score
    def predict(self,x):return np.full(x.num_row(),self.score)


class Types:
    def __init__(self,prob):self.prob=prob;self.calls=0
    def predict(self,x):self.calls+=1;return np.tile(self.prob,(x.num_row(),1))


class TypeNet(torch.nn.Module):
    def __init__(self,prob):super().__init__();self.prob=torch.tensor(prob,dtype=torch.float32);self.calls=0
    def forward(self,x):self.calls+=1;return self.prob.log().repeat(len(x),1)


def model(score=.9,profile='nf'):
    m=TypeEnsemble.__new__(TypeEnsemble);m.profile=profile;m.spec=build_spec(PROFILE,'nids');m.features=FEATURES
    m.classes=['backdoor','ddos','dos','injection','mitm','password','ransomware','scanning','xss']
    m.threshold=.5;m.system_sha256='1'*64;m.a_order=list(reversed(range(9)))
    blocks=[dict(kind='onehot',columns=['PROTOCOL'],categories=['6']),dict(kind='numeric',columns=FEATURES[1:])]
    m.a_pre={'binary':blocks,'type':blocks}
    m.b_pre={'logs':{'columns':FEATURES[1:10],'mean':[0.]*9,'scale':[1.]*9},
        'plain':{'columns':FEATURES[10:],'mean':[0.]*3,'scale':[1.]*3},'categories':{'categories':[['1','17','2','58','6']]}}
    a=np.array([.59,.4]+[.01/7]*7);b=np.array([.01,.98]+[.01/7]*7)
    m.a_binary=Binary(score);m.a_type=Types(a[::-1]);m.b_type=TypeNet(b)
    return m


def case(event='one'):
    return dict(input_contract='shared-case-v1',event_id=event,observations={'nids':{
        'observation_id':'flow:'+event,'source_schema':PROFILE['feature_profile_id'],
        'values':{f:6 if f=='PROTOCOL' else 1 for f in FEATURES}}})


class TypeEnsembleTests(unittest.TestCase):
    def test_labels_are_aligned_before_weighted_argmax(self):
        m=model();r=m.predict_frame(pd.DataFrame([case()['observations']['nids']['values']]))
        self.assertEqual(r.iloc[0].attack_type,'ddos')
        self.assertEqual(r.iloc[0].attack_score,.9)

    def test_normal_skips_both_type_models(self):
        m=model(.2);r=m.predict_frame(pd.DataFrame([case()['observations']['nids']['values']]))
        self.assertIsNone(r.iloc[0].attack_type);self.assertEqual(m.a_type.calls,0);self.assertEqual(m.b_type.calls,0)

    def test_type_failure_clears_score_to_obey_contract(self):
        m=model();m.a_type.prob[0]=np.nan
        batch,_=run_batch([case()],m,'test')
        self.assertEqual(batch['records'][0]['status'],'error')
        self.assertIsNone(batch['records'][0]['attack_score']);self.assertIsNone(batch['records'][0]['attack_type'])

    def test_missing_observation_and_bad_units_are_not_normal(self):
        absent=case('absent');absent['observations']={}
        bad=case('units');bad['observations']['nids']['units']={'DURATION_IN':'s'}
        batch,_=run_batch([absent,bad],model(),'test')
        self.assertEqual([r['status'] for r in batch['records']],['unavailable','invalid_input'])
        self.assertTrue(all(r['attack_score'] is None for r in batch['records']))

    def test_boolean_unknown_protocol_and_fractional_flags_rejected(self):
        cases=[case(str(i)) for i in range(3)]
        for c,(f,v) in zip(cases,[('IN_PKTS',True),('PROTOCOL',250),('TCP_FLAGS',1.5)]):c['observations']['nids']['values'][f]=v
        batch,_=run_batch(cases,model(),'test')
        self.assertTrue(all(r['status']=='invalid_input' and r['attack_score'] is None for r in batch['records']))

    def test_farm_flag_conversion_requires_declared_profile(self):
        frame=pd.DataFrame([case()['observations']['nids']['values']]);frame.TCP_FLAGS=511
        self.assertEqual(model(profile='nf').predict_frame(frame).iloc[0].status,'invalid_input')
        converted,good=model(profile='farm').prepare(frame)
        self.assertTrue(good[0]);self.assertEqual(converted.TCP_FLAGS.iloc[0],255)
        frame.TCP_FLAGS=512;self.assertFalse(model(profile='farm').prepare(frame)[1][0])

    def test_duplicate_event_ids_rejected(self):
        with self.assertRaises(ValueError):run_batch([case(),case()],model(),'test')


if __name__=='__main__':unittest.main()
