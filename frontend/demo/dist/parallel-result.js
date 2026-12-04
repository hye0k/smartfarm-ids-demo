export const VERSION='parallel-observation-v1';
const states=['ok','unavailable','invalid_input','error'];
const finiteScore=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=1;
export function validateParallelReport(value){
 if(!value||value.contract_version!==VERSION||typeof value.demo_only!=='boolean'||value.pairing!=='not_asserted')throw Error('병렬 관측 보고서 형식이 아닙니다.');
 if(['combined_score','weights','final_results','final_label','attack_detected'].some(k=>k in value))throw Error('가중 최종 판정은 지원하지 않습니다.');
 if(typeof value.run_id!=='string'||!value.run_id||typeof value.created_at!=='string'||!['saved_outputs','parallel_commands','illustrative'].includes(value.execution_mode))throw Error('실행 정보가 올바르지 않습니다.');
 if(!Array.isArray(value.channels)||value.channels.length!==2||new Set(value.channels.map(c=>c.modality)).size!==2)throw Error('NIDS와 HIDS 관측 경로가 필요합니다.');
 for(const c of value.channels){
  if(!['nids','hids'].includes(c.modality)||!['completed','unavailable','error'].includes(c.state)||!Array.isArray(c.observations))throw Error('관측 상태 오류');
  if(c.state!=='completed'){if(c.batch!==null||c.policy!==null||c.observations.length)throw Error('미실행 관측에 점수가 있습니다.');continue;}
  const p=c.policy,b=c.batch;
  if(!p||!finiteScore(p.threshold)||!b||b.contract_version!=='output-fusion-v1'||b.modality!==c.modality||!['demo','test','fusion_validation'].includes(b.split)||typeof b.evaluation_id!=='string'||!b.evaluation_id||!/^[a-f0-9]{64}$/.test(b.system_sha256)||b.system_sha256==='0'.repeat(64)||p.system_sha256!==b.system_sha256)throw Error('모델·개별 기준 정보 불일치');
  for(const k of ['source','target','window','threshold_reference'])if(typeof p[k]!=='string'||!p[k].trim())throw Error('관측 출처 정보 누락');
  if(!Array.isArray(b.records)||!b.records.length||b.records.length!==c.observations.length)throw Error('관측 레코드 수 불일치');
  const seen=new Set();
  c.observations.forEach((r,i)=>{
   const raw=b.records[i];
   if(!raw||['event_id','observation_id','status','attack_score','attack_type'].some(k=>r[k]!==raw[k]))throw Error('원본 출력과 표시 결과 불일치');
   if(typeof r.event_id!=='string'||!r.event_id||seen.has(r.event_id)||typeof r.observation_id!=='string'||!r.observation_id||!states.includes(r.status))throw Error('관측 ID·상태 오류');seen.add(r.event_id);
   if(r.attack_type!==null&&(typeof r.attack_type!=='string'||!r.attack_type.trim()))throw Error('유형 오류');
   const verdict=r.status==='ok'?(r.attack_score>=p.threshold?'attack_suspected':'no_attack_alarm'):'no_judgment';
   if((r.status==='ok'&&!finiteScore(r.attack_score))||(r.status!=='ok'&&(r.attack_score!==null||r.attack_type!==null))||r.individual_verdict!==verdict||(verdict==='no_attack_alarm'&&r.attack_type!==null))throw Error('점수·유형·개별 판정 불일치');
  });
 }
 return value;
}

// Shared text for the dialog and its PDF; never derive a combined verdict.
export function parallelReportSections(value){
 validateParallelReport(value);
 const verdicts={attack_suspected:'공격 의심',no_attack_alarm:'현재 공격 경보 없음',no_judgment:'판단 불가'};
 return [
  {title:'보고서 범위',paragraphs:[value.demo_only?'연결 점검용 가상 결과입니다. HIDS 실모델 실행·탐지 성능을 입증하지 않습니다.':'제공된 개별 실행 결과입니다. 출처·실행 이력은 별도 확인이 필요합니다.',`실행 ${value.execution_mode} / ID ${value.run_id} / 생성 ${value.created_at}`,'두 결과는 각각의 관측입니다. 같은 사건 연결과 가중 최종 판정을 만들지 않습니다.']},
  ...value.channels.map(c=>({title:c.modality.toUpperCase()+' 개별 결과',paragraphs:c.state!=='completed'?[`경로 상태 ${c.state} / ${c.message}`,'분석 결과가 없으므로 정상·안전으로 판단하지 않습니다.']:[
   `출처 ${c.policy.source} / 대상 ${c.policy.target} / 구간 ${c.policy.window}`,
   `개별 기준 ${c.policy.threshold} / 선정 근거 ${c.policy.threshold_reference}`,
   `시스템 식별자 ${c.batch.system_sha256} / 평가 ${c.batch.evaluation_id} / 용도 ${c.batch.split}`,
   ...c.observations.map(r=>`${r.event_id} | 관측 ${r.observation_id} | ${verdicts[r.individual_verdict]} | 상태 ${r.status} | 점수 ${r.attack_score??'없음'} | 추정 유형 ${r.attack_type??'미제공'}`)
  ]})),
  {title:'다음 확인과 한계',paragraphs:['공격 의심은 해당 장치의 정상 작업·원본 로그와 대조하세요. 오류·미관측은 입력과 실행 환경을 확인하세요. 경보 없음도 안전 확정이 아닙니다.','점수는 실제 사고 확률이 아니며 두 IDS 점수의 크기를 직접 비교하지 않습니다. 유형 미제공은 유형을 식별하지 못했다는 뜻입니다.','원인 판별·자동 차단·피해 감소는 검증하지 않았습니다. 장치·시각 연결표가 없으면 구성도 위치나 인과관계를 자동 지정하지 않습니다.']}
 ];
}
