import {deviceKey} from './single-observation.js';
import {hidsText} from './hids-runtime.js?v=hids-final-v2';
export function createMonitor(limit=100){
 const records=[],seen=new Set();
 return {
  add(result){
   const o=result.observation,r=result.records?.[0];
   if(!o||!deviceKey(o.device_id)||!Number.isFinite(Date.parse(o.observed_at))||!r||!['ok','unavailable','invalid_input','error'].includes(r.status))throw Error('모니터링 관측 형식 오류');
   if(r.status==='ok'&&(!Number.isFinite(r.attack_score)||r.attack_score<0||r.attack_score>1||!Number.isFinite(result.threshold)))throw Error('모니터링 점수 오류');
   const id=JSON.stringify([o.device_id,o.observation_id]);
   if(seen.has(id))return false;
   seen.add(id);records.push(structuredClone(result));
   if(records.length>limit){const removed=records.shift();seen.delete(JSON.stringify([removed.observation.device_id,removed.observation.observation_id]));}
   return true;
  },
  snapshot(){
   const latest={};
   for(const r of records){const key=deviceKey(r.observation.device_id),prev=latest[key];if(!prev||Date.parse(r.observation.observed_at)>=Date.parse(prev.observation.observed_at))latest[key]=r;}
   return {contract_version:'monitoring-session-v1',delivery_mode:'manual',automatic_collection_connected:false,hids_model_connected:records.some(r=>r.hids_result),equipment_model_connected:records.some(r=>r.equipment_result),retention_limit:limit,records:structuredClone(records),latest:structuredClone(latest)};
  },
  reset(){records.length=0;seen.clear();}
 };
}
export function nidsState(result){const row=result.records[0];return row.status!=='ok'?'unknown':row.attack_score>=result.threshold?'alert':'clear';}
export function monitoringSections(snapshot){
 const alarms=snapshot.records.filter(r=>nidsState(r)==='alert').length;
 return [
  {title:'모니터링 요약',paragraphs:[`수동 전달 관측 ${snapshot.records.length}건 / NIDS 경보 ${alarms}건 / 최근 관측 장치 ${Object.keys(snapshot.latest).length}개.`,`실시간 자동 로그 수집은 연결되지 않았습니다. 현재 브라우저 탭의 최근 ${snapshot.retention_limit}건만 보관하며 새로고침하면 지워집니다. 필요한 결과는 JSON·PDF로 저장하세요.`]},
  {title:'장치별 최근 관측',paragraphs:Object.values(snapshot.latest).map(r=>{const row=r.records[0];return `${r.observation.device_id} / 관측 ${r.observation.observed_at} / 수신 ${r.received_at??'미제공'} / NIDS ${nidsState(r)==='alert'?'공격 의심':nidsState(r)==='clear'?'경보 없음':'판정 불가'} / 점수 ${row.attack_score?.toFixed(6)??'없음'} / 유형 ${row.attack_type??'없음'} / HIDS ${hidsText(r.hids_result)} / E2 ${hidsText(r.equipment_result)}.`;})},
  {title:'관측 이력',paragraphs:snapshot.records.map(r=>`${r.observation.observation_id} · ${r.observation.device_id} · 관측 ${r.observation.observed_at} · NIDS ${r.records[0].status} / ${r.records[0].attack_score?.toFixed(6)??'점수 없음'} / ${r.records[0].attack_type??'유형 없음'} · ${r.observation.synthetic?'시연 메타데이터 포함':'출처 검증 별도'}.`)},
  {title:'확인할 사항과 해석 범위',paragraphs:['경보가 있는 관측의 개별 보고서에서 유형·입력 수치·로그 확인 안내를 확인하세요. 경보 없음은 안전 확정이나 이전 경보의 해결을 뜻하지 않습니다.','구성도는 장치별 최근 관측의 상태입니다. 현재 연결 여부·실제 감염 위치를 확인한 지도가 아닙니다. 늦게 들어온 과거 관측은 이력에 보존하지만 더 최근 장치 상태를 덮어쓰지 않습니다.','E1·E2 독립 연구 모델을 실행하며 개별 결과를 보존합니다. 장치별 자동 수집기는 연결 전입니다. 점수 합산·자동 차단·고장 원인 진단은 수행하지 않습니다.']}
 ];
}
