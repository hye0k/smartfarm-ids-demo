import {inferHybridBatch} from './e2-hybrid-runtime.js';
// Independent research models. No weighted fusion, target input or invented fields.
export function hidsText(r){return !r?'미분석':r.status!=='ok'?'보류 · '+r.reason:(r.attack_score>=r.threshold?'공격 의심':'경보 없음')+' · '+r.attack_score.toFixed(4)+(r.alarm_sources?.length?' · 근거 '+r.alarm_sources.join(' + '):'');}
export function hidsSummary(results,key){const rows=results.filter(r=>r.observation[key]!=null).map(r=>r[key+'_result']);return {provided:rows.length,scored:rows.filter(r=>r?.status==='ok').length,alerts:rows.filter(r=>r?.status==='ok'&&r.attack_score>=r.threshold).length,held:rows.filter(r=>r?.status!=='ok').length};}
export function evaluateTree(tree,x){
 while(tree.leaf_value===undefined){const v=x[tree.split_feature];tree=(Number.isNaN(v)?tree.default_left:v<=Number(tree.threshold))?tree.left_child:tree.right_child;}
 return tree.leaf_value;
}
const numeric=(v)=>v!==null&&v!==undefined&&String(v).trim()!==''&&Number.isFinite(Number(v));
function features(history,artifact){
 const p=artifact.policy,raw=history.at(-1),values={...raw};
 if(p.feature_mode==='dynamic'){
  const actuators=['WaterPumpToTank','WaterPumpFromTank','Light'];
  for(const k of p.raw_required_fields.filter(k=>!actuators.includes(k))){
   for(const lag of [1,5,30])values[k+'__diff'+lag]=Number(raw[k])-Number(history.at(-1-lag)[k]);
   const past=history.slice(-31,-1).map(v=>Number(v[k])).sort((a,b)=>a-b);
   values[k+'__past30deviation']=Number(raw[k])-(past[14]+past[15])/2;
  }
  for(const k of actuators){let n=0;const h=history.slice(-31);for(let i=1;i<h.length;i++)n+=String(h[i][k])!==String(h[i-1][k]);values[k+'__changes30']=n;}
 }
 const x=artifact.numeric.map((k,i)=>(Number(values[k])-artifact.mean[i])/artifact.scale[i]);
 artifact.categorical.forEach((k,i)=>artifact.categories[i].forEach(c=>x.push(String(values[k])===c?1:0)));
 return x;
}
export function inferHIDSBatch(observations,channel,artifact){
 if(channel==='E2'&&artifact.kind==='e2-hybrid-pr-v1')return inferHybridBatch(observations,artifact,inferHIDSBatch(observations,channel,artifact.supervised));
 const p=artifact.policy,key=channel==='E1'?'hids':'equipment',history=new Map(),actuators=new Set(['WaterPumpToTank','WaterPumpFromTank','Light']);
 return observations.map(o=>{
  const base={channel,model:p.model,model_sha256:p.model_sha256,threshold:p.threshold,attack_type:null,attack_score:null};
  const raw=o[key],stream=JSON.stringify([o.device_id,o.source?.sequence_id??'manual-input-order']);
  if(raw==null){history.delete(stream);return {...base,status:'unavailable',reason:'관측 없음'};}
  const bad=p.raw_required_fields.filter(k=>raw[k]===null||raw[k]===undefined||String(raw[k]).trim()===''||((channel==='E2'?!actuators.has(k):artifact.numeric.includes(k))&&!numeric(raw[k])));
  if(bad.length){history.delete(stream);return {...base,status:'invalid_input',reason:'필수 입력 누락·오류: '+bad.join(', ')};}
  const h=history.get(stream)??[];h.push(Object.fromEntries(p.raw_required_fields.map(k=>[k,raw[k]])));if(h.length>p.history_rows_required)h.shift();history.set(stream,h);
  if(h.length<p.history_rows_required)return {...base,status:'unavailable',reason:`연속 ${p.history_rows_required}개 관측 필요 (${h.length}개)`};
  const x=features(h,artifact),logit=artifact.trees.reduce((sum,t)=>sum+evaluateTree(t,x),0),score=1/(1+Math.exp(-logit));
  return {...base,status:'ok',reason:null,attack_score:score};
 });
}
let assets;
async function load(){
 if(!assets)assets=Promise.allSettled(['E1','E2'].map(async channel=>{
  const response=await fetch(new URL(`./hids-models/${channel==='E2'?'E2-hybrid':channel}.json`,import.meta.url));if(!response.ok)throw Error(channel+' 모델 로드 실패');return response.json();
 }));
 return assets;
}
export async function analyzeHIDS(observations){
 const loaded=await load();return Object.fromEntries(['hids','equipment'].map((key,i)=>{
  try{if(loaded[i].status!=='fulfilled')throw loaded[i].reason;return [key,inferHIDSBatch(observations,i===0?'E1':'E2',loaded[i].value)];}
  catch(e){return [key,observations.map(()=>({status:'error',reason:e.message,attack_score:null,attack_type:null}))];}
 }));
}
