import assert from 'node:assert/strict';
import {validateOutputResult,illustrativeResult} from '../dist/output-result.js';
const sample=illustrativeResult();validateOutputResult(sample);
assert.equal(sample.final_results[0].attack_detected,true);assert.equal(sample.final_results[1].attack_detected,false);
for(const mutation of [x=>x.final_results[0].attack_detected=false,x=>x.final_results[0].evidence.hids.attack_score=null,x=>x.final_results[0].combined_score=NaN,x=>x.final_results[0].weights.hids=1]){const bad=structuredClone(sample);mutation(bad);assert.throws(()=>validateOutputResult(bad));}
console.log('PASS: one weighted final verdict, score/decision consistency, null/error rejection');
