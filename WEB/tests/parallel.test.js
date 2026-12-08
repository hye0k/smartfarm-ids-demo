import assert from 'node:assert/strict';
import {validateParallelReport} from '../dist/parallel-result.js';
import {SCENARIOS,buildScenarioResult} from '../dist/parallel-scenarios.js';
for(const s of SCENARIOS)validateParallelReport(buildScenarioResult(s.id));
const value=buildScenarioResult('scanning');
assert.equal(value.channels[0].observations[0].individual_verdict,'attack_suspected');
assert.equal(value.channels[1].observations[0].individual_verdict,'no_attack_alarm');
for(const mutate of [v=>v.combined_score=.5,v=>v.channels[0].observations[0].individual_verdict='no_attack_alarm',v=>v.channels[0].policy.threshold=true,v=>v.channels[0].batch.records[0].attack_score=NaN,v=>v.channels[1].policy.system_sha256='a'.repeat(64),v=>v.channels[1].modality='nids']){const bad=structuredClone(value);mutate(bad);assert.throws(()=>validateParallelReport(bad));}
for(const id of ['missing','failure']){const r=buildScenarioResult(id);assert.equal(r.channels[0].state,'completed');assert.notEqual(r.channels[1].state,'completed');}
assert.ok(buildScenarioResult('sensor').channels.every(c=>!c.observations.length));
assert.throws(()=>buildScenarioResult('unknown'));
console.log('PASS all 8 scenarios, separate verdicts, one-side failure/missing, no fused output and import validation');
