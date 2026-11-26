// Browser demo adapter. Real pairing and selected policies remain server-owned.
export function weightedDemo(branches,{nidsWeight=.5,threshold=.5,linkage='scenario_composition'}={}){
 if(!Number.isFinite(nidsWeight)||nidsWeight<0||nidsWeight>1||!Number.isFinite(threshold)||threshold<0||threshold>1)throw Error('Invalid demo policy');
 if(!['scenario_composition','unpaired'].includes(linkage))throw Error('Real pairing must be verified by the server');
 const n=branches.find(p=>p.modality==='nids'),h=branches.find(p=>p.modality==='hids');
 if(!n||!h||branches.length!==2||n.event_id!==h.event_id||n.run_id!==h.run_id)throw Error('Mismatched observations');
 const valid=n.status==='ok'&&h.status==='ok';
 if(valid&&[n.attack_score,h.attack_score].some(x=>!Number.isFinite(x)||x<0||x>1))throw Error('Invalid branch score');
 const reason=linkage==='unpaired'?'unpaired_records':!valid?'missing_or_failed_branch':null;
 const score=reason?null:nidsWeight*n.attack_score+(1-nidsWeight)*h.attack_score;
 return {contract_version:'0.2.0-experimental',policy_version:'weighted-binary-v1',policy_id:`web-demo-n${nidsWeight}-t${threshold}`,policy_status:'demo_only',run_id:n.run_id,event_id:n.event_id,linkage,status:reason?'abstained':'scored',abstention_reason:reason,attack_detected:reason?null:score>=threshold,combined_score:score,weights:{nids:nidsWeight,hids:1-nidsWeight},threshold,score_semantics:'experimental_uncalibrated_weighted_attack_score',binary_disagreement:valid?n.attack_detected!==h.attack_detected:null,branch_predictions:branches,pairing_reference:null,selection_reference:null,limitations:['허구 예시 전용이며 실제 모델 추론·최적 가중치·결합 성능이 아닙니다.','미보정 점수의 가중합은 사고 발생 확률이 아닙니다.','고장 판별과 자동 대응은 지원하지 않습니다.']};
}
export const abstentionText={unpaired_records:'같은 사건의 짝이 없어 결합을 보류합니다.',missing_or_failed_branch:'한쪽 입력이 없거나 처리에 실패해 결합을 보류합니다.'};
