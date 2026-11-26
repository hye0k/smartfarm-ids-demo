import assert from 'node:assert/strict';
import {buildEvent,createWeightedReport} from '../dist/demo-engine.js';
import {weightedDemo} from '../dist/weighted-fusion.js';
const event=buildEvent('ddos',4),ps=event.result.branch_predictions;
assert.equal(event.weighted_result.binary_disagreement,true);
assert.equal(weightedDemo(ps,{nidsWeight:0}).attack_detected,false);
assert.equal(weightedDemo(ps,{nidsWeight:1}).attack_detected,true);
assert.equal(weightedDemo(ps,{threshold:.9}).attack_detected,false);
assert.equal(weightedDemo(ps,{linkage:'unpaired'}).abstention_reason,'unpaired_records');
for(const option of [{missingHost:true},{hostError:true}]){
 const e=buildEvent('ddos',8,option);assert.equal(e.result.attack_detected,true);
 assert.equal(e.weighted_result.status,'abstained');assert.equal(e.weighted_result.combined_score,null);
}
assert.throws(()=>weightedDemo(ps,{nidsWeight:NaN}));
assert.throws(()=>weightedDemo(ps,{linkage:'same_event'}));
const edge=structuredClone(ps);edge.forEach(p=>p.attack_score=.5);
assert.equal(weightedDemo(edge).attack_detected,true);
const report=createWeightedReport([event],'ddos',event.result.run_id);
assert.equal(report.metrics,null);assert.equal(report.legacy_report.contract_version,'0.1.0');
assert.equal(report.weighted_results[0].binary_disagreement,true);
console.log('PASS: weights, threshold equality, disagreement, missing/error, unpaired, report envelope');
