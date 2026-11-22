export const scenarios={
  normal:{title:'정상 운영',description:'센서와 관리 서버의 주기적인 통신',nids:'Normal',hids:'Normal',traffic:[12,18,15,21,17,24,19,16],fault:false},
  ddos:{title:'DDoS · 통신량 폭증',description:'외부 통신이 게이트웨이에 집중되는 가정',nids:'ddos',hids:'RDOS',traffic:[14,19,30,160,370,580,710,660],fault:false},
  scan:{title:'Scanning · 서비스 탐색',description:'여러 서비스에 접속을 시도하는 가정',nids:'scanning',hids:'Generic_scanning',traffic:[11,17,28,57,88,105,93,116],fault:false},
  fault:{title:'장비 고장 · 가정 시연',description:'온도 센서 고장을 시나리오로 가정한 화면',nids:'Normal',hids:'Normal',traffic:[17,14,12,10,11,9,12,10],fault:true},
  combined:{title:'공격 + 고장 · 가정 시연',description:'네트워크 공격과 온도 센서 고장을 함께 가정',nids:'ddos',hids:'RDOS',traffic:[15,20,33,180,390,560,680,720],fault:true}
};
export const TOTAL_STEPS=8;
const LIMITS=['MOCK: 고정된 허구 예시 출력이며 실제 모델 추론이 아닙니다.','서로 다른 네트워크·호스트 자료를 같은 사건으로 가정한 화면 시연입니다.','현장 정답 확률·실제 피해·자동 대응 효과를 입증하지 않습니다.'];
function prediction(kind,label,step,missing,runId){
 const normal=label==='Normal';const p=normal?.91:.94;const probs=normal?{Normal:p,[kind==='nids'?'ddos':'RDOS']:1-p}:{Normal:1-p,[label]:p};
 return {contract_version:'0.1.0',run_id:runId,event_id:`mock-event-${step}`,observation_id:`mock-${kind}-${step}`,modality:kind,status:missing?'unavailable':'ok',model_id:`fictional-${kind}-ensemble`,model_version:'mock-only',algorithm:'soft_vote',model_sha256:'0'.repeat(64),feature_profile_id:`fictional-${kind}-profile`,label_namespace:kind==='nids'?'nf_ton_iot_v2':'x_iiotid',normal_label:'Normal',predicted_label:missing?null:label,class_probabilities:missing?{}:probs,attack_detected:missing?null:!normal,attack_score:missing?null:1-probs.Normal,fault_detected:null,fault_score:null,score_semantics:'uncalibrated_model_probability',evidence:missing?[]:[{kind:'observation',feature:kind==='nids'?'example_packets':'example_host_load',value:step,description:'고정된 허구 예시 관측; 모델의 개별 원인 설명이 아닙니다.'}],latency_ms:0,limitations:[...LIMITS,'고장 판별은 미지원입니다.'],error_code:missing?'NO_HOST_OBSERVATION':null};
}
export function buildEvent(scenarioId,step,{missingHost=false,runId='00000000-0000-4000-8000-000000000004'}={}){
 if(!scenarios[scenarioId]||!Number.isInteger(step)||step<1||step>TOTAL_STEPS)throw Error('Invalid replay event');
 const scenario=scenarios[scenarioId],detected=step>=4&&scenario.nids!=='Normal';
 const nids=prediction('nids',detected?scenario.nids:'Normal',step,false,runId);
 // A deliberate example disagreement: host detection follows the network by one interval.
 const hids=prediction('hids',detected&&step>=5?scenario.hids:'Normal',step,missingHost,runId);
 const attack=nids.attack_detected||hids.attack_detected?true:missingHost?null:false;
 const result={contract_version:'0.1.0',run_id:runId,event_id:nids.event_id,policy_version:'or-v1',linkage:'scenario_composition',integration_scope:'composed_demo',fused:true,state:attack===true?'attack_suspected_fault_unknown':'insufficient_evidence',attack_detected:attack,fault_detected:null,type_disagreement:!!(nids.attack_detected&&hids.attack_detected),branch_predictions:[nids,hids],limitations:[...LIMITS,'고장 근거가 없어 fault_detected는 null입니다.']};
 return {seq:step,replay_offset_ms:step*3000,asset_ids:detected?['gateway-01','server-01']:[],result,packets:scenario.traffic[step-1],assumedFault:scenario.fault&&step>=3,scenarioId};
}
export function createReport(events,scenarioId,runId){
 const attack=events.some(e=>e.result.attack_detected===true),scenario=scenarios[scenarioId];
 return {contract_version:'0.1.0',run_id:runId,mode:'mock',generated_at:new Date().toISOString(),scenario_id:scenarioId,integration_scope:'composed_demo',provenance_summary:['FICTIONAL_FIXTURE: 고정된 허구 관측·예시 예측. 공개 데이터 재생 API와 실제 모델은 아직 연결되지 않았습니다.'],model_versions:['fictional-nids-ensemble:mock-only','fictional-hids-ensemble:mock-only'],processed_events:events.length,failed_events:events.filter(e=>e.result.branch_predictions.some(p=>p.status!=='ok')).length,results:events.map(e=>e.result),recommendations:[{code:attack?'CHECK_NETWORK_LOGS':'CHECK_OBSERVATION_COVERAGE',target_asset_ids:['gateway-01'],text:attack?'보안 담당자가 게이트웨이·대상 서버의 통신량과 접속 로그를 확인하세요. 자동 차단이나 제어값 변경은 실행하지 않습니다.':'공격 경보가 없더라도 관측 범위와 입력 누락을 확인하세요. 이 결과는 무감염·정상 작동의 보증이 아닙니다.',human_review_required:true},...(scenario.fault?[{code:'SCENARIO_ASSUMED_FAULT',target_asset_ids:['temperature-01'],text:'시나리오에서 가정한 온도 센서 고장입니다. 실제 모델의 판정이 아니며 유지보수 담당자의 별도 점검이 필요합니다.',human_review_required:true}]:[])],auto_action_executed:false,metrics:null,limitations:[...LIMITS,'고장 정답과 고장 모델이 없어 고장·복합 원인 판별 성능을 측정하지 않습니다.','정답·실제 예측이 없으므로 정확도·Macro-F1·FAR을 계산하지 않습니다.']};
}
