export function validateOutputResult(result){
 if(result?.contract_version!=='output-fusion-v1'||!Array.isArray(result.final_results)||!result.final_results.length||typeof result.evaluation_id!=='string')throw new Error('지원하지 않는 결과 파일입니다.');
 const ids=new Set();const number=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=1;
 for(const r of result.final_results){
  if(typeof r.event_id!=='string'||!r.event_id||ids.has(r.event_id))throw new Error('중복되거나 잘못된 사례 ID입니다.');ids.add(r.event_id);
  if(!number(r.weights?.nids)||!number(r.weights?.hids)||Math.abs(r.weights.nids+r.weights.hids-1)>1e-9||!number(r.threshold))throw new Error('잘못된 정책입니다.');
  const n=r.evidence?.nids,h=r.evidence?.hids;
  if(!n||!h||n.event_id!==r.event_id||h.event_id!==r.event_id||![n,h].every(x=>['ok','unavailable','error','invalid_input'].includes(x.status)))throw new Error('관측 연결을 확인할 수 없습니다.');
  for(const x of [n,h])if(x.status==='ok'?!number(x.attack_score):x.attack_score!==null)throw new Error('잘못된 IDS 점수입니다.');
  if(n.status!=='ok'||h.status!=='ok'){
   if(r.final_label!=='insufficient_evidence'||r.attack_detected!==null||r.combined_score!==null)throw new Error('입력 오류를 정상/공격으로 확정할 수 없습니다.');
  }else{
   const score=r.weights.nids*n.attack_score+r.weights.hids*h.attack_score,attack=score>=r.threshold;
   if(!number(r.combined_score)||Math.abs(score-r.combined_score)>1e-8||r.attack_detected!==attack||r.final_label!==(attack?'attack_suspected':'no_attack_alarm'))throw new Error('가중 결과가 일치하지 않습니다.');
  }
 }return result;
}
export function illustrativeResult(){
 const rows=[{n:.8,h:.2,w:.7},{n:.8,h:.2,w:.25}].map((x,i)=>{
  const event='fiction-'+i,score=x.w*x.n+(1-x.w)*x.h,attack=score>=.5;
  return {event_id:event,final_label:attack?'attack_suspected':'no_attack_alarm',attack_detected:attack,combined_score:score,weights:{nids:x.w,hids:1-x.w},threshold:.5,
   evidence:{nids:{event_id:event,observation_id:event+':n',status:'ok',attack_score:x.n,attack_type:null},hids:{event_id:event,observation_id:event+':h',status:'ok',attack_score:x.h,attack_type:null}}};
 });return {contract_version:'output-fusion-v1',evaluation_id:'fiction-only-not-an-experiment',demo_only:true,final_results:rows};
}
