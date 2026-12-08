import assert from 'node:assert/strict';
import {FLOW_FIELDS,deviceKey,observationRow} from '../dist/single-observation.js';
import {SINGLE_SAMPLES} from '../dist/single-samples.js';
assert.equal(SINGLE_SAMPLES.length,3);assert.equal(FLOW_FIELDS.length,13);
for(const sample of SINGLE_SAMPLES){
 assert.ok(deviceKey(sample.device_id));assert.equal(sample.hids,null);
 const row=observationRow(sample);assert.equal(Object.keys(row).length,14);
 assert.ok(!('target' in row)&&!('device_id' in row)&&!('hids' in row));
 assert.deepEqual(row,observationRow({...sample,target:{target_binary:99,attack_fine:'fake'},device_id:'SF-GW-01'}));
}
assert.throws(()=>observationRow(SINGLE_SAMPLES));
assert.throws(()=>observationRow({...SINGLE_SAMPLES[0],device_id:'unknown'}));
assert.throws(()=>observationRow({...SINGLE_SAMPLES[0],observed_at:'not-time'}));
assert.equal(observationRow({...SINGLE_SAMPLES[0],nids:{}}).IN_BYTES,'');
console.log('PASS one observation, automatic device-ID mapping, 13-feature whitelist, missing values retained and fictional targets excluded');
