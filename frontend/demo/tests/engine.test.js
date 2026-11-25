import assert from 'node:assert/strict';
import {scenarios,TOTAL_STEPS,buildEvent,createReport,explainEvent} from '../dist/demo-engine.js';
import {readFileSync} from 'node:fs';
for(const id of Object.keys(scenarios)){
 const events=Array.from({length:TOTAL_STEPS},(_,i)=>buildEvent(id,i+1));
 assert.equal(events[0].result.attack_detected,false,'Scenario selection must not pre-trigger detection');
 assert.equal(events.at(-1).result.attack_detected,scenarios[id].nids!=='Normal');
 assert(events.every(e=>e.result.fault_detected===null),'Never invent fault model evidence');
 const report=createReport(events,id,events[0].result.run_id);
 assert.equal(report.mode,'mock');assert.equal(report.metrics,null);assert.equal(report.auto_action_executed,false);
 assert.equal(report.processed_events,TOTAL_STEPS);
 for(const e of events)for(const p of e.result.branch_predictions){assert(Math.abs(Object.values(p.class_probabilities).reduce((a,b)=>a+b,0)-1)<1e-6);}
}
const missing=buildEvent('normal',3,{missingHost:true});assert.equal(missing.result.attack_detected,null);
assert.equal(missing.result.branch_predictions[1].status,'unavailable');
assert.equal(buildEvent('ddos',5,{missingHost:true}).result.attack_detected,true,'Host missing must not erase network alarm');
assert.equal(buildEvent('ddos',4).result.branch_predictions[1].attack_detected,false,'Expose example disagreement');
assert.throws(()=>buildEvent('unknown',1));assert.throws(()=>buildEvent('ddos',0));
console.log('PASS: five scenarios, delayed detection, missing host, fault limitations, report semantics');
const error=buildEvent('normal',3,{hostError:true});
assert.equal(error.result.attack_detected,null);
assert.equal(error.result.branch_predictions[1].status,'error');
assert.equal(error.result.branch_predictions[1].predicted_label,null);
assert.deepEqual(error.result.branch_predictions[1].class_probabilities,{});
assert.equal(error.result.branch_predictions[1].attack_score,null);
assert.equal(buildEvent('ddos',5,{hostError:true}).result.attack_detected,true);
assert.equal(createReport([error],'normal',error.result.run_id).failed_events,1);
assert(explainEvent(error).unknowns.some(x=>x.includes('처리에 실패')));
assert(explainEvent(missing).unknowns.some(x=>x.includes('입력이 없어')));
assert(explainEvent(buildEvent('ddos',5)).estimates.some(x=>x.includes('유형 ddos 추정')));
for(const value of Object.values(explainEvent(null)))assert(value.length);
const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8');
assert(/value="fault" disabled/.test(html));assert(/value="combined" disabled/.test(html));
for(const section of ['facts','estimates','unknowns','checks'])assert(html.includes(`id="${section}-list"`));
assert(html.includes('href="learning.html"'));
console.log('PASS: error is not Normal, positive alarm survives error, verification states and blocked future features');
