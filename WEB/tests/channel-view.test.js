import assert from 'node:assert/strict';
import {channelState,channelResults,channelThreshold} from '../dist/channel-view.js';
const both={observation:{nids:{},hids:{}},threshold:.5,records:[{status:'ok',attack_score:.2}],hids_result:{status:'ok',attack_score:.8,threshold:.7}};
const host={observation:{hids:{}},records:[{status:'unavailable',attack_score:null}],hids_result:{status:'ok',attack_score:.1,threshold:.7}};
const warmup={observation:{equipment:{}},records:[{status:'unavailable',attack_score:null}],equipment_result:{status:'unavailable',attack_score:null,threshold:.8}};
const equip={observation:{equipment:{}},records:[{status:'unavailable',attack_score:null}],equipment_result:{status:'ok',attack_score:.8,threshold:.8}};
const all=[both,host,warmup,equip];
assert.equal(channelState(both,'nids'),'clear');assert.equal(channelState(both,'hids'),'alert');
assert.deepEqual(channelResults(all,'nids'),[both]);
assert.deepEqual(channelResults(all,'hids','alert'),[both]);assert.deepEqual(channelResults(all,'hids','clear'),[host]);
assert.deepEqual(channelResults(all,'equipment','held'),[warmup]);assert.deepEqual(channelResults(all,'equipment','alert'),[equip]);
assert.equal(channelThreshold(both,'hids'),.7);assert.equal(channelResults(all,'nids','held').length,0,'host-only rows must not inflate NIDS held count');
assert.equal(channelResults(all,'equipment','clear').length,0);assert.throws(()=>channelState(both,'unknown'));
console.log('PASS IDS-specific input scope, conflicting verdicts, threshold boundaries and warmup/state filtering');

// Default fictional logs exercise all states through the unchanged real models.
const {readFileSync}=await import('node:fs');
const {BrowserNIDS}=await import('../dist/nids-runtime.js');
const {observationRow}=await import('../dist/single-observation.js');
const {inferHIDSBatch}=await import('../dist/hids-runtime.js');
const {parseRecordFile}=await import('../dist/record-analysis.js');
const read=p=>JSON.parse(readFileSync(new URL('../dist/'+p,import.meta.url),'utf8'));
const demo=read('record-examples/demo-logs.json');
const observations=parseRecordFile(JSON.stringify(demo),'demo.json');
assert.equal(observations.length,100);
assert.ok(observations.every(o=>o.synthetic&&o.source.kind==='authored_synthetic'&&!('target' in o)&&!('attack_score' in o)));
for(const [key,channel,expected] of [['nids','NIDS',{alert:8,clear:8,held:4}],['hids','E1',{alert:8,clear:8,held:4}],['equipment','E2',{alert:20,clear:10,held:30}]]){
 const rows=observations.filter(o=>o[key]!=null),model=read(key==='nids'?read('model/manifest.json').artifact:`hids-models/${channel==='E2'?'E2-hybrid':channel}.json`);
 const runtime=key==='nids'?new BrowserNIDS(model):null;
 const predictions=runtime?rows.map(o=>runtime.predict(observationRow(o),o.profile)):inferHIDSBatch(rows,channel,model);
 const threshold=runtime?runtime.threshold:model.policy.threshold;
 const counts={alert:0,clear:0,held:0};for(const p of predictions){counts[p.status!=='ok'?'held':p.attack_score>=threshold?'alert':'clear']++;if(p.status!=='ok')assert.equal(p.attack_score,null);}
 assert.deepEqual(counts,expected);
}
console.log('PASS default authored logs cover alert/clear/held using actual frozen models, no embedded target or scores');
