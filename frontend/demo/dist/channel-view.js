export const CHANNEL_LABELS={nids:'NIDS',hids:'HIDS · 호스트',equipment:'HIDS · 설비'};
export function channelRow(result,channel){
 if(!Object.hasOwn(CHANNEL_LABELS,channel))throw Error('지원하지 않는 IDS');
 return channel==='nids'?result.records[0]:result[channel+'_result']??{status:'unavailable',attack_score:null,attack_type:null,reason:'분석 결과 없음'};
}
export function channelThreshold(result,channel){return channel==='nids'?result.threshold:result[channel+'_result']?.threshold;}
export function channelState(result,channel){
 const row=channelRow(result,channel),threshold=channelThreshold(result,channel);
 return row.status!=='ok'||!Number.isFinite(row.attack_score)||!Number.isFinite(threshold)?'held':row.attack_score>=threshold?'alert':'clear';
}
export function channelResults(results,channel,state='all'){
 return results.filter(r=>r.observation[channel]!=null&&(state==='all'||channelState(r,channel)===state));
}
