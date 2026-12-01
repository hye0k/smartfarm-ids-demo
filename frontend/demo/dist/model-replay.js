import {NIDS_REPLAY} from './nids-replay-data.js';
const protocols={tcp_flood:6,udp_flood:17,icmp_flood:1,http_flood:6,mqtt_flood:6};
export function replayForScenario(r){
 const label=r.scenario_id==='normal'?'Normal':r.attack_label;
 if(!label)return null;
 const protocol=protocols[r.scenario_id];
 const sample=NIDS_REPLAY.samples.find(s=>s.source_label===label&&(protocol===undefined||s.inputs.PROTOCOL===protocol));
 if(!sample)return null;
 return {...sample,threshold:NIDS_REPLAY.threshold,source:NIDS_REPLAY.source,split:NIDS_REPLAY.split,system_sha256:NIDS_REPLAY.system_sha256,
  mapping_note:['http_flood','mqtt_flood'].includes(r.scenario_id)?'범용 TCP DDoS 표본입니다. HTTP·MQTT 세부 공격을 재현한 표본은 아닙니다.':'공개 데이터의 관련 범주 표본입니다. 선택한 장치에서 수집한 트래픽은 아닙니다.'};
}
export function replayOutcome(sample){return sample.status!=='ok'?'판정 불가':sample.attack_score>=sample.threshold?'공격 의심':'공격 경보 없음';}
