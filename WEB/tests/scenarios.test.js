import assert from 'node:assert/strict';
import {SCENARIOS,buildScenarioResult,visualTargets} from '../dist/scenarios.js';
import {validateOutputResult} from '../dist/output-result.js';

assert.equal(SCENARIOS.length,8);
for(const scenario of SCENARIOS){
 const result=buildScenarioResult(scenario.id);
 validateOutputResult(result);
 assert.equal(result.demo_only,true);
 for(const evidence of Object.values(result.final_results[0].evidence))assert.equal(evidence.attack_type,null);
 assert.deepEqual(visualTargets(result,null),[]);
 assert.deepEqual(visualTargets({...result,demo_only:false},scenario),[]);
}
for(const id of ['missing','sensor']){
 const row=buildScenarioResult(id).final_results[0];
 assert.equal(row.final_label,'insufficient_evidence');
 assert.equal(row.combined_score,null);
 assert.equal(row.attack_detected,null);
}
assert.equal(buildScenarioResult('ddos').final_results[0].attack_detected,true);
assert.equal(buildScenarioResult('disagreement').final_results[0].attack_detected,false);
assert.throws(()=>buildScenarioResult('unknown'));
console.log('PASS: eight illustrative scenarios, missing-input abstention, weighted disagreement, no invented asset mapping');
