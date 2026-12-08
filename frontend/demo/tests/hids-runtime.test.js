import assert from 'node:assert/strict';
import fs from 'node:fs';
import {inferHIDSBatch,hidsText} from '../dist/hids-runtime.js';
import {parseRecordFile,analysisReportSections} from '../dist/record-analysis.js';
import {liveReportSections} from '../dist/plain-report.js';
for(const channel of ['E1','E2']){
 const model=JSON.parse(fs.readFileSync(new URL(`../dist/hids-models/${channel}.json`,import.meta.url)));
 const text=fs.readFileSync(new URL(`../dist/record-examples/${channel.toLowerCase()}-heldout.json`,import.meta.url),'utf8');
 const observations=parseRecordFile(text,'sample.json'),key=channel==='E1'?'hids':'equipment';
 const output=inferHIDSBatch(observations,channel,model);
 assert.equal(output.filter(r=>r.status==='ok').length,channel==='E1'?50:70);
 const changed=structuredClone(observations);changed.forEach(o=>{o.target={target_binary:999};o.reference_label={binary:999};o[key].Class='Attack';o[key].label=1;});
 assert.deepEqual(inferHIDSBatch(changed,channel,model),output,'targets/extra fields excluded');
 const missing=structuredClone(observations);delete missing[0][key][model.policy.raw_required_fields[0]];
 const fail=inferHIDSBatch(missing,channel,model);assert.equal(fail[0].attack_score,null);assert.equal(fail[0].status,'invalid_input');
 if(channel==='E2'){
  assert.equal(fail[30].status,'unavailable');assert.equal(fail[31].status,'ok');
  const isolate=structuredClone(observations);isolate[30].device_id='SF-TEMP-01';assert.equal(inferHIDSBatch(isolate,channel,model)[30].status,'unavailable','no history across devices');
  const future=structuredClone(observations);future[99].equipment.WaterLevel=999999;
  assert.deepEqual(inferHIDSBatch(future,channel,model).slice(0,99),output.slice(0,99),'no future leakage');
 }
 const r={observation:observations.at(-1),records:[{status:'unavailable',attack_score:null,attack_type:null}],threshold:.5,[key+'_result']:output.at(-1)};
 assert.match(JSON.stringify(analysisReportSections([r],'sample.json')),/LightGBM/);
 assert.match(JSON.stringify(liveReportSections(r)),new RegExp(hidsText(output.at(-1)).replace(/[.*+?^${}()|[\]\\]/g,'\\$&')));
}
console.log('PASS HIDS real measurement input, target exclusion, required fields, warmup, device isolation, no future leakage and reports');
