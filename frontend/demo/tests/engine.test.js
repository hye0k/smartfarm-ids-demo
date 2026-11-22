import assert from 'node:assert/strict';
import {scenarios,TOTAL_STEPS,buildEvent,createReport} from '../dist/demo-engine.js';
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
