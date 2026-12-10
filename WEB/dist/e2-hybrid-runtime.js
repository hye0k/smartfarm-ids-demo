// Saved normal-relation parameters only. No fitting, labels or future observations.
function lowerBound(a,x){let lo=0,hi=a.length;while(lo<hi){const m=(lo+hi)>>>1;if(a[m]<x)lo=m+1;else hi=m;}return lo;}
function median(a){const n=a.length;return n%2?a[n>>>1]:(a[n/2-1]+a[n/2])/2;}
function relationStep(raw,params,state){
 const details=[];
 for(let i=0;i<params.relations.length;i++){
  const r=params.relations[i],st=state[i]??={queue:[],sorted:[],z:[]};
  let x=r.inputs.map(k=>Number(raw[k]));
  if(r.kind==='poly2'){const [a,b]=x;x=[a,b,a*b,a*a,b*b];}
  x=[1,...x];
  if(x.length!==r.w.length)throw Error('관계식 입력 차원 불일치');
  const predicted=x.reduce((s,v,j)=>s+(v-r.mu[j])/r.sd[j]*r.w[j],0);
  const residual=Number(raw[r.target])-predicted;
  const prior=st.queue.length,adaptive=prior>=Math.floor(params.adaptive_window_rows/4);
  const center=adaptive?median(st.sorted):r.center;
  const z=Math.min(1000,Math.max(0,Math.abs(residual-center)/r.scale));
  st.z.push(z);if(st.z.length>params.smooth_rows)st.z.shift();
  const ratio=(st.z.reduce((s,v)=>s+v,0)/st.z.length)/r.ref_q99_train_normal/r.threshold;
  if(!Number.isFinite(ratio))throw Error('관계식 점수 계산 오류');
  details.push({target:r.target,ratio,alarm:ratio>=1,prior_observations:prior,baseline:adaptive?'previous_window_median':'training_center_startup'});
  st.queue.push(residual);st.sorted.splice(lowerBound(st.sorted,residual),0,residual);
  if(st.queue.length>params.adaptive_window_rows){const old=st.queue.shift();st.sorted.splice(lowerBound(st.sorted,old),1);}
 }
 return details;
}
export function inferHybridBatch(observations,artifact,supervisedResults){
 const history=new Map(),policy=artifact.policy;
 return observations.map((o,i)=>{
  const sup=supervisedResults[i],stream=JSON.stringify([o.device_id,o.source?.sequence_id??'manual-input-order']);
  const base={...sup,model:policy.model,model_sha256:policy.model_sha256,threshold:policy.threshold,attack_score:null,attack_type:null,exploratory:true,score_semantics:'normalized maximum branch ratio, not probability'};
  if(o.equipment==null||sup.status==='invalid_input'||sup.status==='error'){history.delete(stream);return base;}
  try{
   const state=history.get(stream)??[];history.set(stream,state);
   const relations=relationStep(o.equipment,artifact.relations,state);
   const relationRatio=Math.max(...relations.map(r=>r.ratio));
   const relation={ratio:relationRatio,threshold:1,alarm:relationRatio>=1,relations};
   if(sup.status!=='ok')return {...base,components:{supervised:{status:sup.status,attack_score:null,threshold:sup.threshold},relation},reason:sup.reason};
   const supRatio=sup.attack_score/sup.threshold,ratio=Math.max(supRatio,relationRatio);
   const score=ratio/(1+ratio);
   if(!Number.isFinite(score))throw Error('결합 점수 계산 오류');
   return {...base,status:'ok',reason:null,attack_score:score,alarm_sources:[...(supRatio>=1?['E2-SUP']:[]),...(relationRatio>=1?['REL-PR']:[])],components:{supervised:{status:'ok',attack_score:sup.attack_score,threshold:sup.threshold,alarm:supRatio>=1},relation},context_note:relations.some(r=>r.baseline==='training_center_startup')?'관계식은 과거900관측 전까지 저장 학습 중심값 사용; 사후 탐색 모델':'직전 최대3600관측 잔차 중앙값 사용; 관측 간격 미검증'};
  }catch(e){history.delete(stream);return {...base,status:'error',reason:e.message};}
 });
}
