// Consistency validation for an exported benchmark replay, not a signature or
// independent authentication of the publisher/model weights.
export function validateJointReplay(r){
 const fail=()=>{throw Error('공통 v2 결과 형식 또는 판정·점수의 일관성이 맞지 않습니다.');};
 if(r?.protocol_version!=='joint-v2'||r.dataset_id!=='x-joint-grouped-v2'||typeof r.technical_check_only!=='boolean'||r.events?.length!==8)fail();
 for(const key of ['data_manifest_sha256','model_lock_sha256','selection_sha256'])if(!/^[a-f0-9]{64}$/.test(r[key]))fail();
 const policy=r.policy;
 if(!policy||policy.status!==(r.technical_check_only?'demo_only':'validation_selected_not_tested'))fail();
 const wn=policy.weights?.nids,wh=policy.weights?.hids,t=policy.threshold;
 if(![wn,wh,t].every(x=>Number.isFinite(x)&&x>=0&&x<=1)||Math.abs(wn+wh-1)>1e-9)fail();
 const report=r.report,legacy=report?.legacy_report;
 if(report?.report_kind!=='weighted_benchmark'||legacy?.scenario_id!=='recorded'||legacy?.mode!==(r.technical_check_only?'mock':'model')||report.auto_action_executed!==false||report.metrics!==null||legacy.metrics!==null||legacy.auto_action_executed!==false)fail();
 const seen=new Set();
 for(const [i,e] of r.events.entries()){
  const w=e.weighted_result,ps=w?.branch_predictions;
  if(e.seq!==i+1||e.assumedFault!==false||e.scenarioId!=='recorded'||seen.has(w?.event_id))fail();seen.add(w.event_id);
  if(!ps||ps.length!==2||new Set(ps.map(p=>p.modality)).size!==2||!ps.every(p=>['nids','hids'].includes(p.modality)))fail();
  for(const p of ps){
   const vals=Object.values(p.class_probabilities||{}),normal=p.class_probabilities?.Normal;
   if(p.status!=='ok'||p.event_id!==w.event_id||p.run_id!==legacy.run_id||p.fault_detected!==null||p.fault_score!==null||!p.model_id?.startsWith('joint-v2-')||!Number.isFinite(normal)||vals.some(x=>!Number.isFinite(x)||x<0||x>1)||Math.abs(vals.reduce((a,b)=>a+b,0)-1)>1e-6)fail();
   if(p.class_probabilities[p.predicted_label]!==Math.max(...vals)||p.attack_detected!==(p.predicted_label!=='Normal')||Math.abs(p.attack_score-(1-normal))>1e-6)fail();
   if(!r.technical_check_only){const ref=policy.model_references?.[p.modality];if(ref?.model_id!==p.model_id||ref.model_sha256!==p.model_sha256)fail();}
  }
  const n=ps.find(p=>p.modality==='nids'),h=ps.find(p=>p.modality==='hids'),score=wn*n.attack_score+wh*h.attack_score;
  if(w.run_id!==legacy.run_id||e.result.run_id!==legacy.run_id||e.result.event_id!==w.event_id||w.status!=='scored'||w.linkage!=='same_event'||!w.pairing_reference||w.policy_id!==policy.policy_id||w.policy_status!==policy.status||Math.abs(w.combined_score-score)>1e-6||w.attack_detected!==(score>=t)||w.binary_disagreement!==(n.attack_detected!==h.attack_detected))fail();
  if(w.threshold!==t||w.weights.nids!==wn||w.weights.hids!==wh||JSON.stringify(e.result.branch_predictions)!==JSON.stringify(ps))fail();
  if(e.result.attack_detected!==(n.attack_detected||h.attack_detected)||e.result.fault_detected!==null)fail();
 }
 if(JSON.stringify(legacy.results)!==JSON.stringify(r.events.map(e=>e.result))||JSON.stringify(report.weighted_results)!==JSON.stringify(r.events.map(e=>e.weighted_result)))fail();
 return r;
}
