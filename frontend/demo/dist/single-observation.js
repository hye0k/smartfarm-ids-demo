import {DEVICES} from './devices.js';
export const FLOW_FIELDS=[
 ['PROTOCOL','프로토콜 번호','TCP 6 / UDP 17 / ICMP 1'],['IN_BYTES','정방향 바이트','byte'],['IN_PKTS','정방향 패킷','개'],['OUT_BYTES','역방향 바이트','byte'],['OUT_PKTS','역방향 패킷','개'],['DURATION_IN','정방향 지속시간','ms'],['DURATION_OUT','역방향 지속시간','ms'],['MAX_IP_PKT_LEN','최대 IP 패킷 길이','byte'],['TCP_FLAGS','전체 TCP 플래그','정수 비트값'],['CLIENT_TCP_FLAGS','클라이언트 TCP 플래그','정수 비트값'],['SERVER_TCP_FLAGS','서버 TCP 플래그','정수 비트값'],['TCP_WIN_MAX_IN','정방향 최대 TCP 윈도','byte'],['TCP_WIN_MAX_OUT','역방향 최대 TCP 윈도','byte']
];
export function deviceKey(id){return Object.keys(DEVICES).find(key=>DEVICES[key].id===id);}
export function validateObservation(observation){
 if(!observation||Array.isArray(observation)||observation.input_contract!=='single-observation-v1')throw Error('관측 한 건을 입력하세요.');
 if(!deviceKey(observation.device_id))throw Error('구성도에 등록된 장치 ID가 필요합니다.');
 if(!observation.observation_id||typeof observation.observation_id!=='string'||!observation.observed_at||!/^\d{4}-\d{2}-\d{2}T.+(?:Z|[+-]\d{2}:\d{2})$/.test(observation.observed_at)||!Number.isFinite(Date.parse(observation.observed_at)))throw Error('관측 ID와 유효한 관측 시간이 필요합니다.');
 if(observation.nids!=null&&(!['nf','farm'].includes(observation.profile)))throw Error('입력 프로필이 올바르지 않습니다.');
 if(observation.nids!=null&&(typeof observation.nids!=='object'||Array.isArray(observation.nids)))throw Error('네트워크 관측은 객체 또는 null이어야 합니다.');
 if(observation.hids!=null&&(typeof observation.hids!=='object'||Array.isArray(observation.hids)))throw Error('호스트 관측은 객체 또는 null이어야 합니다.');
 if(observation.nids==null&&observation.hids==null)throw Error('네트워크 또는 호스트 관측이 필요합니다.');
 return observation;
}
export function observationRow(observation){
 validateObservation(observation);
 if(!observation.nids)throw Error('네트워크 관측이 없습니다.');
 // Explicit whitelist excludes device metadata, scenario and targets from inference.
 return {row_id:observation.observation_id,...Object.fromEntries(FLOW_FIELDS.map(([key])=>[key,observation.nids[key]??'']))};
}
export function parseObservationFile(text){
 if(typeof text!=='string'||new TextEncoder().encode(text).length>1024*1024)throw Error('1MB 이하 JSON 파일을 사용하세요.');
 let observation;try{observation=JSON.parse(text.replace(/^\uFEFF/,''));}catch{throw Error('JSON 파일 형식을 확인하세요.');}
 validateObservation(observation);return observation;
}
