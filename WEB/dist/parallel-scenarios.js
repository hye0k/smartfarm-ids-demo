export const SCENARIOS=[
 {id:'normal',title:'정상 통신',subtitle:'두 관측에 경보 없음',n:.12,h:.16,story:'센서의 정기 전송과 서버 내부 활동을 살펴보는 가상 사례입니다.'},
 {id:'ddos',title:'통신 집중',subtitle:'두 경로의 공격 의심',n:.94,h:.83,type:'ddos',story:'게이트웨이로 통신이 집중되고 서버 활동에도 이상이 있는 가상 사례입니다.'},
 {id:'scanning',title:'탐색 의심',subtitle:'네트워크 관측만 경고',n:.82,h:.16,type:'scanning',story:'네트워크는 공격 의심, 호스트는 경보 없음으로 각각 표시합니다.'},
 {id:'password',title:'인증 시도 의심',subtitle:'추가 인증 로그 확인',n:.74,h:.65,type:'password',story:'인증 관련 확인이 필요한 상황입니다. 플로우만으로 로그인 실패 횟수를 알 수는 없습니다.'},
 {id:'load',title:'장비 부하 증가',subtitle:'호스트 관측만 경고',n:.28,h:.86,story:'호스트 쪽 경고를 네트워크의 낮은 점수로 덮어쓰지 않습니다. 원인을 확정하지 않습니다.'},
 {id:'missing',title:'호스트 관측 없음',subtitle:'네트워크 결과는 유지',n:.87,h:null,type:'ddos',story:'호스트 입력이 없어도 유효한 네트워크 관측 결과를 확인할 수 있습니다.'},
 {id:'failure',title:'호스트 실행 오류',subtitle:'한쪽 실패를 격리',n:.72,h:null,hError:true,type:'scanning',story:'호스트 분석이 실패한 상황의 표시 예시입니다. 두 결과를 합산하지 않습니다.'},
 {id:'sensor',title:'센서 측정 이상',subtitle:'현재 입력 범위 밖',n:null,h:null,story:'온도값 하나는 두 IDS의 필수 입력을 대신하지 못합니다. 센서 고장 진단이 아닙니다.'}
];
export function buildScenarioResult(id){
 const s=SCENARIOS.find(s=>s.id===id);if(!s)throw Error('알 수 없는 시나리오');
 const channels=['nids','hids'].map(m=>{
  const score=m==='nids'?s.n:s.h,sha=(m==='nids'?'a':'b').repeat(64);
  if(score===null)return {modality:m,state:m==='hids'&&s.hError?'error':'unavailable',message:m==='hids'&&s.hError?'가상 추론 오류':'가상 관측 없음',policy:null,batch:null,observations:[]};
  const threshold=.5,raw={event_id:`demo:${m}:${id}`,observation_id:`illustrative:${m}:${id}`,status:'ok',attack_score:score,attack_type:score>=threshold?(m==='nids'?s.type??null:null):null};
  return {modality:m,state:'completed',message:'가상 예시',policy:{threshold,threshold_reference:'설명용 기준 0.5 · 실제 모델 기준 아님',system_sha256:sha,source:'가상 시나리오',target:m==='nids'?'게이트웨이 통신 관측 예시':'관리 서버 내부 관측 예시',window:'가상 구간 · 실제 사건 연결 아님'},batch:{contract_version:'output-fusion-v1',evaluation_id:`illustrative:${m}`,split:'demo',modality:m,system_sha256:sha,records:[raw]},observations:[{...raw,individual_verdict:score>=threshold?'attack_suspected':'no_attack_alarm'}]};
 });
 return {contract_version:'parallel-observation-v1',run_id:'illustrative:'+id,created_at:new Date().toISOString(),execution_mode:'illustrative',demo_only:true,pairing:'not_asserted',scope:'별도 관측 예시. 실제 탐지·사건 연결·가중 최종 판정 없음.',channels};
}
