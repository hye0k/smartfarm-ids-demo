import {DEVICES} from './devices.js';
// Display association is supplied by the user, never inferred from a target label.
export function summarizeLiveNIDS(result,deviceId){
 if(!DEVICES[deviceId])throw Error('구성도에 연결할 장치를 선택하세요.');
 if(result.contract_version!=='nids-browser-run-v1'||!['browser_live_inference','observation_received','execution_error'].includes(result.execution_mode)||!Array.isArray(result.records)||!result.records.length||!Number.isFinite(result.threshold)||result.threshold<0||result.threshold>1)throw Error('실제 NIDS 실행 결과가 필요합니다.');
 const valid=result.records.filter(r=>r.status==='ok');
 if(result.execution_mode!=='browser_live_inference'&&valid.length)throw Error('미실행 결과에는 유효한 탐지 점수를 표시할 수 없습니다.');
 if(valid.some(r=>!Number.isFinite(r.attack_score)||r.attack_score<0||r.attack_score>1))throw Error('유효하지 않은 공격 점수');
 const alarms=valid.filter(r=>r.attack_score>=result.threshold),invalid=result.records.length-valid.length;
 return {device_id:deviceId,device_name:DEVICES[deviceId].name,binding_source:result.display_binding?.binding_source??'observation_metadata',verified_device_identity:false,
  mode:alarms.length?'alert':invalid?'unavailable':'no_alarm',total:result.records.length,alarms:alarms.length,no_alarm:valid.length-alarms.length,invalid,
  max_score:valid.length?Math.max(...valid.map(r=>r.attack_score)):null,
  attack_types:[...new Set(alarms.map(r=>r.attack_type).filter(Boolean))]};
}
