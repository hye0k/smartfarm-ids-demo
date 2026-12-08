import assert from 'node:assert/strict';
import {DEVICE_SCENARIOS,scenariosForDevice,buildDeviceDemo} from '../dist/device-scenarios.js';
import {DEVICES} from '../dist/devices.js';
assert.equal(new Set(DEVICE_SCENARIOS.map(s=>s.id)).size,DEVICE_SCENARIOS.length);
let combinations=0;
for(const key of Object.keys(DEVICES)){
 assert.ok(scenariosForDevice(key).length>=3);
 for(const s of scenariosForDevice(key)){
  const r=buildDeviceDemo(key,s.id);combinations++;
  assert.equal(r.model_execution,false);assert.equal(r.demo_only,true);assert.equal(r.device_id,key);
  assert.ok(r.limitation&&r.nids.location&&r.hids.location);
  assert.ok(!('combined_score' in r)&&!('attack_score' in r.nids)&&!('attack_score' in r.hids));
  if(['false_sensor','forged_command','sensor_fault'].includes(s.id)){assert.equal(r.nids.level,'unsupported');assert.equal(r.highlight_nids,false);assert.equal(r.highlight_hids,false);}
  if(['temperature','humidity','irrigation','ventilation','switch'].includes(key))assert.notEqual(r.hids.status,'model_pending');
 }
}
assert.equal(buildDeviceDemo('server','hids_missing').hids.status,'unavailable');
assert.equal(buildDeviceDemo('server','collector_error').hids.status,'error');
assert.throws(()=>buildDeviceDemo('temperature','xss'));
assert.throws(()=>scenariosForDevice('missing'));
console.log(`PASS ${DEVICE_SCENARIOS.length} detailed scenarios, ${combinations} device combinations, observation coverage and no fabricated model scores`);
