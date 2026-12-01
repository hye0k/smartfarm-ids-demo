export const VERSION='parallel-observation-v1';
const states=['ok','unavailable','invalid_input','error'];
const finiteScore=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=1;
export function validateParallelReport(value){
 if(!value||value.contract_version!==VERSION||typeof value.demo_only!=='boolean'||value.pairing!=='not_asserted')throw Error('病렬 관측 보고서 형식이 아닙니다.'.replace('病','병'));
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
