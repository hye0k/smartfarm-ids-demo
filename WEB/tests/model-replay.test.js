import assert from 'node:assert/strict';
import {NIDS_REPLAY} from '../dist/nids-replay-data.js';
import {replayForScenario,replayOutcome} from '../dist/model-replay.js';
import {buildDeviceDemo} from '../dist/device-scenarios.js';
assert.equal(NIDS_REPLAY.binary_source,'A');
assert.equal(NIDS_REPLAY.type_source,'A');
assert.equal(NIDS_REPLAY.type_weights,undefined);
assert.equal(NIDS_REPLAY.features.length,13);
assert.match(NIDS_REPLAY.package_sha256,/^[a-f0-9]{64}$/);
for(const s of NIDS_REPLAY.samples){
 assert.equal(s.status,'ok');assert.equal(Object.keys(s.inputs).length,13);
 assert.ok(s.attack_score>=0&&s.attack_score<=1);
 if(s.attack_score<NIDS_REPLAY.threshold)assert.equal(s.attack_type,null);
}
const tcp=replayForScenario(buildDeviceDemo('gateway','tcp_flood'));
const udp=replayForScenario(buildDeviceDemo('gateway','udp_flood'));
assert.equal(tcp.inputs.PROTOCOL,6);assert.equal(udp.inputs.PROTOCOL,17);
assert.notEqual(tcp.sample_id,udp.sample_id);
assert.notEqual(tcp.attack_score,udp.attack_score);
assert.equal(replayForScenario(buildDeviceDemo('temperature','false_sensor')),null);
assert.equal(replayForScenario(buildDeviceDemo('gateway','host_load')),null);
assert.equal(replayForScenario(buildDeviceDemo('gateway','icmp_flood')),null);
assert.equal(replayForScenario(buildDeviceDemo('server','injection')).predicted_label,'password');
assert.equal(replayOutcome({...udp,attack_score:0}),'공격 경보 없음');
assert.equal(replayForScenario(buildDeviceDemo('temperature','tcp_flood')).sample_id,tcp.sample_id);
assert.match(replayForScenario(buildDeviceDemo('server','http_flood')).mapping_note,/세부 공격/);
console.log('PASS frozen public replay provenance, protocol matching, preserved mistakes, unsupported fallback and no device-derived score');
