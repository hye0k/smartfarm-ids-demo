import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateJointReplay} from '../dist/joint-replay.js';
const fixture=JSON.parse(readFileSync(new URL('../dist/joint-readiness-replay.json',import.meta.url),'utf8'));
assert.equal(validateJointReplay(fixture).technical_check_only,true);
for(const mutate of [r=>r.events[0].weighted_result.attack_detected=!r.events[0].weighted_result.attack_detected,
 r=>r.technical_check_only=false,r=>r.policy.weights.nids=-1,
 r=>r.events[0].weighted_result.branch_predictions[0].fault_detected=false,
 r=>r.events[0].weighted_result.branch_predictions[0].attack_score=NaN,
 r=>r.events[0].weighted_result.branch_predictions[0].attack_score=.333]){
 const bad=structuredClone(fixture);mutate(bad);assert.throws(()=>validateJointReplay(bad));
}
console.log('PASS: joint replay validation, technical/actual distinction, score/decision consistency');
