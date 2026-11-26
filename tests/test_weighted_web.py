"""Browser fixture parity and separate report envelope, without model evaluation."""
import json, subprocess, unittest
from pathlib import Path
from backend.contract_runtime import validate
from backend.weighted_fusion import weighted_fuse

ROOT=Path(__file__).resolve().parents[1]

class WeightedWeb(unittest.TestCase):
 def test_browser_matches_server_and_report_schema(self):
  script="""
import {buildEvent,createWeightedReport} from './frontend/demo/dist/demo-engine.js';
const events=[];
for(const weightedOptions of [{},{nidsWeight:0},{nidsWeight:1},{threshold:.9},{linkage:'unpaired'}])events.push(buildEvent('ddos',4,{weightedOptions}));
for(const missing of [{missingHost:true},{hostError:true}])events.push(buildEvent('ddos',8,missing));
console.log(JSON.stringify({events,report:createWeightedReport(events,'ddos',events[0].result.run_id)}));
"""
  data=json.loads(subprocess.check_output(['node','--input-type=module','-e',script],cwd=ROOT,text=True,encoding='utf-8'))
  validate('weighted_demo_report',data['report'])
  for event in data['events']:
   w=event['weighted_result'];validate('weighted_fusion',w)
   policy=dict(policy_id=w['policy_id'],status='demo_only',weights=w['weights'],threshold=w['threshold'],score_transform='identity_uncalibrated',selection_reference=None,model_references=None)
   expected=weighted_fuse(w['branch_predictions'],w['linkage'],policy)
   for key in ['status','abstention_reason','attack_detected','combined_score','binary_disagreement']:
    self.assertEqual(expected[key],w[key],key)
