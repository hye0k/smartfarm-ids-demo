import {BrowserNIDS} from './nids-runtime.js?v=farm43-v1';
import {observationRow} from './single-observation.js';
let loaded;
async function load(){
 if(!loaded)loaded=(async()=>{
  const response=await fetch('model/manifest.json',{cache:'no-store'});if(!response.ok)throw Error('모델 명세를 불러올 수 없습니다.');const manifest=await response.json();
  const r=await fetch(manifest.artifact,{cache:'no-store'});if(!r.ok)throw Error('모델 파일을 불러올 수 없습니다.');const data=await r.arrayBuffer();
  const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',data))].map(n=>n.toString(16).padStart(2,'0')).join('');
  if(hash!==manifest.artifact_sha256)throw Error('모델 파일 검증 실패');return {runtime:new BrowserNIDS(JSON.parse(new TextDecoder().decode(data))),manifest};
 })().catch(e=>{loaded=null;throw e;});return loaded;
}
self.onmessage=async({data})=>{const id=data.id;try{const {runtime,manifest}=await load();const hasNetwork=data.observation.nids!=null;const results=hasNetwork?runtime.predictRows([observationRow(data.observation)],data.observation.profile):[{row_id:data.observation.observation_id,status:'unavailable',attack_score:null,attack_type:null,reason:'네트워크 관측 없음 · NIDS 미실행'}];self.postMessage({id,ok:true,result:{contract_version:'nids-browser-run-v1',execution_mode:hasNetwork?'browser_live_inference':'observation_received',binary_source:manifest.binary_source,type_source:manifest.type_source,type_validation:manifest.type_validation??'NF-only',model_artifact_sha256:hasNetwork?manifest.artifact_sha256:null,python_system_sha256:hasNetwork?manifest.python_system_sha256:null,threshold:manifest.threshold,profile:data.observation.profile??null,records:results,created_at:new Date().toISOString()}});}catch(error){self.postMessage({id,ok:false,error:error.message});}};
