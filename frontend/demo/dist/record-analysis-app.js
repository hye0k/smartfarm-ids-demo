import {DEVICES} from './devices.js';
import {deviceKey} from './single-observation.js';
import {parseRecordFile,recordState,summarizeRecords,analysisReportSections} from './record-analysis.js?v=farm43-v1';
import {kstInputToISO,filterObservationTime,channelLogs,observationTimeLabel} from './record-logs.js?v=fictional-demo-v1';
import {downloadReportPDF} from './report-pdf.js';
import {renderReportDocument} from './report-layout.js';
import {analyzeHIDS,hidsText,hidsSummary} from './hids-runtime.js?v=hids-final-v2';
import {CHANNEL_LABELS,channelRow,channelThreshold,channelState,channelResults} from './channel-view.js';
const $=s=>document.querySelector(s);
const make=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const stateText={alert:'공격 의심',clear:'경보 없음',held:'미실행·보류'};
let input=[],results=[],filename='',worker=null,busy=false,sequence=0,filter='all',channel='nids',selected=null,timeRange={start:null,end:null};
const hash=async text=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))),n=>n.toString(16).padStart(2,'0')).join('');
function status(text,error=false){$('#live-status').textContent=text;$('#live-status').classList.toggle('input-error',error);}
function save(value,name){const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const a=make('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function controls(){for(const n of document.querySelectorAll('#live-analysis input,#live-analysis button'))n.disabled=busy;$('#live-run').disabled=busy||!input.length;$('#live-download').disabled=busy||!visibleResults().length;for(const n of document.querySelectorAll('#analysis-report,#analysis-json'))n.disabled=busy||!visibleResults().length;}
function load(text,name){
 if(busy)return;
 input=[];$('#live-run').disabled=true;$('#upload-preview').hidden=true;
 try{
  input=parseRecordFile(text,name);filename=name;
  const p=$('#upload-preview');p.replaceChildren(make('h3',name));p.hidden=true;
  p.append(make('p',`${input.length}건 · 장치 ${new Set(input.map(o=>o.device_id)).size}개 · 네트워크 ${input.filter(o=>o.nids).length}건 · 호스트 ${input.filter(o=>o.hids).length}건 · 설비 ${input.filter(o=>o.equipment).length}건`));
  p.append(make('p','NIDS A·호스트 E1·설비 E2를 개별 실행합니다. E2는 같은 장치·수집열의 연속 31개 관측이 필요하며 앞 30개는 보류합니다. 파일 순서가 수집 순서여야 합니다. 점수를 합치거나 사건을 자동 연결하지 않습니다.','analysis-note'));
  const d=make('details'),s=make('summary','입력 메타데이터 확인');d.append(s);
  const table=make('table',undefined,'input-table');for(const o of input){const tr=make('tr');tr.append(make('td',o.observed_at),make('td',o.device_id),make('td',o.observation_id),make('td',observationTimeLabel(o)));table.append(tr);}d.append(table);p.append(d);
  renderDemoLogs(input);status(`예시 로그 ${input.length}건 입력 완료 · NIDS ${input.filter(o=>o.nids).length}건 / 호스트 ${input.filter(o=>o.hids).length}건 / 설비 ${input.filter(o=>o.equipment).length}건 · 로그 분석을 누르세요.`);
 }catch(e){status(e.message,true);}controls();
}
$('#observation-file').addEventListener('change',async e=>{const file=e.target.files[0];if(!file||busy)return;try{if(file.size>2*1024*1024)throw Error('2MB 이하 파일을 사용하세요.');load(await file.text(),file.name);}catch(err){input=[];$('#upload-preview').hidden=true;status(err.message,true);controls();}finally{e.target.value='';}});
async function samples(){
 try{const r=await fetch('observation-samples/catalog.json');if(!r.ok)throw Error('샘플 목록을 불러올 수 없습니다.');for(const entry of await r.json()){
  const card=make('article',undefined,'upload-sample-card');card.append(make('strong',entry.name),make('small',entry.file+' · '+entry.device_id));
  const a=make('a','파일 받기','button subtle');a.href='observation-samples/'+entry.file;a.download=entry.file;
  const b=make('button','불러오기','button subtle');b.type='button';b.addEventListener('click',async()=>{if(busy)return;try{const response=await fetch(a.href);if(!response.ok)throw Error('샘플을 불러올 수 없습니다.');const text=await response.text();if(await hash(text)!==entry.sha256)throw Error('샘플 해시 검증 실패');load(text,entry.file);}catch(e){status(e.message,true);}});const actions=make('div');actions.append(a,b);card.append(actions);$('#upload-samples').append(card);
 }}catch(e){status(e.message,true);}
}
samples();
$('#load-batch').addEventListener('click',async()=>{if(busy)return;try{const r=await fetch('record-examples/observations.json');if(!r.ok)throw Error('예제 파일을 불러올 수 없습니다.');load(await r.text(),'observations.json');}catch(e){status(e.message,true);}});
function predict(observation){
 if(!worker)worker=new Worker(new URL('./nids-worker.js?v=farm43-v2',import.meta.url),{type:'module'});
 const id=++sequence;
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{worker?.terminate();worker=null;reject(Error('모델 실행 시간이 초과됐습니다.'));},60000);
  worker.onmessage=({data})=>{if(data.id!==id)return;clearTimeout(timer);data.ok?resolve(data.result):reject(Error(data.error));};
  worker.onerror=()=>{clearTimeout(timer);worker?.terminate();worker=null;reject(Error('모델 실행 오류가 발생했습니다.'));};worker.postMessage({id,observation});
 });
}
async function analyzeLoaded(){
 if(busy||!input.length)return;busy=true;controls();const batch=structuredClone(input),source=filename,started=performance.now(),next=[];
 let errorCount=0;
 const channels=await analyzeHIDS(batch);
 for(let i=0;i<batch.length;i++){
  const o=batch[i];status(`실제 모델 분석 중 · ${i+1}/${batch.length}건`);const received=new Date().toISOString(),start=performance.now();
  let result;try{result=await predict(o);}catch(e){errorCount++;result={contract_version:'nids-browser-run-v1',execution_mode:'execution_error',threshold:0,records:[{row_id:o.observation_id,status:'error',attack_score:null,attack_type:null,reason:e.message}]};}
  const r={...result,hids_result:channels.hids[i],equipment_result:channels.equipment[i],observation:o,filename:source,delivery_mode:'manual',received_at:received,input_sha256:await hash(JSON.stringify(o)),elapsed_ms:performance.now()-start,display_binding:{device_id:deviceKey(o.device_id),binding_source:'observation_metadata',verified_device_identity:false}};next.push(r);
 }
 results=next;filter='all';selected=null;timeRange={start:null,end:null};$('#time-start').value='';$('#time-end').value='';busy=false;$('#live-results').replaceChildren();render();controls();
 for(const r of results)window.dispatchEvent(new CustomEvent('nids-live-result',{detail:r}));
 const first=channelResults(visibleResults(),channel,filter)[0];if(first)select(first);
 status(`처리 완료 · ${results.length}건 · ${(performance.now()-started).toFixed(0)}ms${errorCount?' · 실행 오류 '+errorCount+'건 (보류로 보존)':''}`);
 $('#analysis-board').focus({preventScroll:true});$('#analysis-board').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});
}
$('#live-run').addEventListener('click',analyzeLoaded);
function select(r){selected=r.observation.observation_id+'|'+r.observation.device_id;window.dispatchEvent(new CustomEvent('nids-record-selected',{detail:r}));for(const tr of $('#analysis-rows').children)tr.classList.toggle('active',tr.dataset.key===selected);$('#selected-record-label').textContent=r.observation.observation_id;}
function visibleResults(){return filterObservationTime(results,timeRange);}
function chart(list){
 const label=CHANNEL_LABELS[channel];$('#channel-chart-title').textContent='관측 시각별 '+label+' 점수';
 const root=$('#analysis-timeline');root.replaceChildren();
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 900 180');svg.setAttribute('role','img');svg.setAttribute('aria-label','관측 시각별 '+label+' 공격 점수. 각 점은 개별 관측이며 연속선으로 연결하지 않습니다.');
 if(!list.length){root.append(make('p','선택한 IDS·시간·상태에 해당하는 관측이 없습니다. 빈 구간은 정상 판정이 아닙니다.'));return;}
 const times=list.map(r=>Date.parse(r.observation.observed_at)),min=Math.min(...times),max=Math.max(...times);
 const line=(x1,y1,x2,y2,color)=>{const n=document.createElementNS(ns,'line');for(const [k,v] of Object.entries({x1,y1,x2,y2,stroke:color}))n.setAttribute(k,v);svg.append(n);};
 line(48,15,48,140,'#b7cec2');line(48,140,875,140,'#b7cec2');
 const text=(x,y,label)=>{const n=document.createElementNS(ns,'text');n.setAttribute('x',x);n.setAttribute('y',y);n.setAttribute('font-size','13');n.setAttribute('fill','#526c63');n.textContent=label;svg.append(n);};
 for(const score of [0,.5,1])text(8,143-score*120,String(score));
 const thresholds=[...new Set(list.filter(r=>channelState(r,channel)!=='held').map(r=>channelThreshold(r,channel)))];if(thresholds.length===1){const y=140-thresholds[0]*120;line(48,y,875,y,'#b9842a');text(650,y-6,'경보 기준 '+thresholds[0].toFixed(3));}
 list.forEach((r,i)=>{const state=channelState(r,channel),row=channelRow(r,channel),p=document.createElementNS(ns,'circle'),x=max===min?460:48+(times[i]-min)/(max-min)*827,y=state==='held'?160:140-row.attack_score*120;p.setAttribute('cx',x);p.setAttribute('cy',y);p.setAttribute('r',6);p.setAttribute('fill',state==='alert'?'#b93e32':state==='held'?'#b9842a':'#24765a');p.setAttribute('tabindex','0');p.setAttribute('role','button');p.classList.add('chart-point');const label=`${r.observation.observed_at} ${r.observation.device_id} ${stateText[state]} ${row.attack_score??'점수 없음'}`;p.setAttribute('aria-label',label);const title=document.createElementNS(ns,'title');title.textContent=label;p.append(title);p.addEventListener('click',()=>select(r));p.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(r);}});svg.append(p);});
 const clock=t=>new Date(t).toLocaleString('ko-KR',{timeZone:'Asia/Seoul',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false});text(48,178,clock(min));if(max!==min)text(720,178,clock(max));
 root.append(svg,make('p','가로축: 관측 시각(KST). 빨강: 공격 의심 · 초록: 경보 없음 · 주황: 미실행·보류. 점수는 사고 확률이 아닙니다. 같은 위치의 점은 겹칠 수 있으므로 아래 표에서 전체 기록을 확인하세요.'));
}
function render(){
 const list=visibleResults(),s=summarizeRecords(list);$('#analysis-board').hidden=!results.length;$('#analysis-file').textContent=results[0]?.filename??'';$('#analysis-period').textContent=`선택 ${s.count}/${results.length}건 · 관측 범위 ${s.first??"없음"} ~ ${s.last??"없음"} · 장치 ${s.devices}개 · 가상 표시 ${s.synthetic}건`;
 const nidsSummary=summarizeRecords(list.filter(r=>r.observation.nids!=null));const metrics=$('#analysis-summary');metrics.replaceChildren();for(const [value,label,cls] of [[nidsSummary.count,'NIDS 입력',''],[nidsSummary.alerts,'NIDS 공격 의심','alert'],[nidsSummary.clear,'NIDS 경보 없음',''],[nidsSummary.held,'NIDS 미실행·보류','held']]){const box=make('div',undefined,cls);box.append(make('strong',String(value)),make('span',label));metrics.append(box);}for(const [key,label] of [['hids','E1 호스트'],['equipment','E2 설비']]){const v=hidsSummary(list,key),box=make('div');box.append(make('strong',String(v.alerts)),make('span',label+' 공격 의심 · 경보 없음 '+(v.scored-v.alerts)+' · 보류 '+v.held+' · 분석 '+v.scored+'/'+v.provided+'건'));metrics.append(box);}renderChannel();renderLogs(list);$('#time-status').textContent=`현재 시간 선택: ${timeRange.start??'처음부터'} ~ ${timeRange.end??'끝까지'} · ${list.length}건. 보고서·JSON도 이 시간대로 저장합니다.`;for(const n of document.querySelectorAll('#analysis-report,#analysis-json,#live-download'))n.disabled=busy||!list.length;
}
function renderRows(){
 const root=$('#analysis-rows');root.replaceChildren();for(const r of [...channelResults(visibleResults(),channel,filter)].sort((a,b)=>Date.parse(a.observation.observed_at)-Date.parse(b.observation.observed_at))){const state=channelState(r,channel);const o=r.observation,row=channelRow(r,channel),tr=make('tr');tr.dataset.key=o.observation_id+'|'+o.device_id;tr.classList.toggle('active',tr.dataset.key===selected);
  tr.append(make('td',o.observed_at),make('td',DEVICES[deviceKey(o.device_id)].name));const td=make('td'),badge=make('span',stateText[state],'state-badge '+state);td.append(badge);tr.append(td,make('td',row.attack_score?.toFixed(4)??'—'),make('td',row.attack_type??'—'),make('td',o.reference_label?.scenario??o.target?.attack_fine??'미제공'),make('td',hidsText(r.hids_result)),make('td',hidsText(r.equipment_result)));const action=make('td'),b=make('button',o.observation_id);b.type='button';b.addEventListener('click',()=>{select(r);$('#results').scrollIntoView({behavior:'smooth',block:'start'});});action.append(b);tr.append(action);root.append(tr);
 }if(!root.children.length){const tr=make('tr'),td=make('td','해당하는 기록이 없습니다.');td.colSpan=9;tr.append(td);root.append(tr);}for(const b of document.querySelectorAll('[data-record-filter]'))b.setAttribute('aria-pressed',String(b.dataset.recordFilter===filter));
}
for(const b of document.querySelectorAll('[data-record-filter]'))b.addEventListener('click',()=>{filter=b.dataset.recordFilter;renderChannel();});
function renderChannel(){
 const list=channelResults(visibleResults(),channel,filter),label=CHANNEL_LABELS[channel];
 for(const b of document.querySelectorAll('[data-ids-channel]'))b.setAttribute('aria-pressed',String(b.dataset.idsChannel===channel));
 $('#channel-result-heading').textContent=label+' 결과';
 $('#channel-view-note').textContent=label+' 입력이 있는 기록 '+channelResults(visibleResults(),channel).length+'건 중 '+list.length+'건 표시 · 상태 필터는 선택한 IDS의 판정 기준입니다. 보고서는 선택 시간대의 세 IDS 결과를 모두 포함합니다.';
 $('#record-status-filter').setAttribute('aria-label',label+' 결과 필터');
 chart(list);renderRows();
 if(list.length&&!list.some(r=>r.observation.observation_id+'|'+r.observation.device_id===selected))select(list[0]);
 if(!list.length){selected=null;$('#selected-record-label').textContent='';window.dispatchEvent(new Event('nids-selection-cleared'));}
}
for(const b of document.querySelectorAll('[data-ids-channel]'))b.addEventListener('click',()=>{
 channel=b.dataset.idsChannel;filter='all';renderChannel();
 const list=channelResults(visibleResults(),channel);if(list.length)select(list[0]);
});
function exportValue(){return {contract_version:'record-analysis-session-v1',filename:results[0]?.filename,time_selection:timeRange,total_file_records:results.length,summary:summarizeRecords(visibleResults()),model_policy:'NF pretrained A + Farm43 300 trees; type A reference only, not Farm-validated; B research-only',hids_model_connected:true,equipment_model_connected:true,records:visibleResults()};}
for(const id of ['#live-download','#analysis-json'])$(id).addEventListener('click',()=>{if(results.length)save(exportValue(),'smartfarm-record-analysis.json');});
$('#analysis-report').addEventListener('click',()=>{
 const list=visibleResults();if(!list.length)return;const s=summarizeRecords(list);
 const sections=analysisReportSections(list,results[0].filename,timeRange).map(section=>section.title!=='관측별 결과'?section:{title:section.title,paragraphs:['시간순으로 정렬한 개별 결과입니다. 경보 건수는 정확도나 실제 사고 건수가 아닙니다.'],table:{columns:['관측 시각 / ID','장치','NIDS 판정','점수','추정 유형','참조 시나리오','E1 호스트','E2 설비'],weights:[2.2,1,1.1,.8,.9,1,1.4,1.4],rows:[...list].sort((a,b)=>Date.parse(a.observation.observed_at)-Date.parse(b.observation.observed_at)).map(r=>[r.observation.observed_at+'\n'+r.observation.observation_id,r.observation.device_id,stateText[recordState(r)]+(r.records[0].reason?'\n'+r.records[0].reason:''),r.records[0].attack_score?.toFixed(6)??'—',r.records[0].attack_type??'—',r.observation.reference_label?.scenario??r.observation.target?.attack_fine??'미제공',hidsText(r.hids_result),hidsText(r.equipment_result)])}});
 renderReportDocument($('#analysis-report-content'),{title:'관측 기록 분석 보고서',subtitle:'선택한 기록과 시간 범위에 대한 분석 결과',meta:[['입력 파일',results[0].filename],['관측 장치',s.devices+'개'],['관측 시작',s.first??'없음'],['관측 종료',s.last??'없음']],metrics:[['분석 요청',s.count+'건'],['NIDS 경보',s.alerts+'건'],['E1 경보',hidsSummary(list,'hids').alerts+'건'],['E2 경보',hidsSummary(list,'equipment').alerts+'건']],sections});
 $('#analysis-report-status').textContent='';$('#analysis-report-dialog').showModal();
});
$('#analysis-report-close').addEventListener('click',()=>$('#analysis-report-dialog').close());
$('#analysis-report-json').addEventListener('click',()=>save(exportValue(),'smartfarm-record-analysis.json'));
$('#analysis-report-pdf').addEventListener('click',async()=>{const b=$('#analysis-report-pdf');b.disabled=true;$('#analysis-report-status').textContent='PDF 생성 중…';try{await downloadReportPDF($('#analysis-report-content'));$('#analysis-report-status').textContent='PDF를 저장했습니다.';}catch(e){$('#analysis-report-status').textContent='저장 실패: '+e.message;}finally{b.disabled=false;}});
$('#reset-button').addEventListener('click',()=>{results=[];selected=null;$('#analysis-board').hidden=true;controls();});
controls();

function renderLogs(list){
 for(const [key,prefix] of [['hids','host'],['equipment','equipment']]){
  const logs=channelLogs(list,key),root=$('#'+prefix+'-log-list');root.replaceChildren();$('#'+prefix+'-log-count').textContent=`선택 시간대 ${logs.length}건 · 기록 원문 조회`;
  if(!logs.length){root.append(make('p','선택한 시간대에 제공된 기록이 없습니다. 정상 판정이 아닙니다.','channel-empty'));continue;}
  for(const log of logs){const d=make('details',undefined,'input-log-entry'),summary=make('summary',log.observed_at+' · '+log.device_id);summary.append(make('span',log.observation_id+' · '+log.time_source,'log-origin'));d.append(summary,make('p',log.inference?hidsText(log.inference)+' · 모델 '+log.inference.model+' · 기준 '+log.inference.threshold:'모델 미연결·미분석'),make('pre',JSON.stringify(log.payload,null,2)));root.append(d);}
 }
}
function updateTime(range){
 filterObservationTime(results,range);timeRange=range;render();
 const view=channelResults(visibleResults(),channel,filter);if(!view.some(r=>r.observation.observation_id+'|'+r.observation.device_id===selected)){if(view.length)select(view[0]);else{selected=null;$('#selected-record-label').textContent='';window.dispatchEvent(new Event('nids-selection-cleared'));}}
}
$('#time-range-form').addEventListener('submit',e=>{e.preventDefault();try{const next={start:kstInputToISO($('#time-start').value),end:kstInputToISO($('#time-end').value)};updateTime(next);$('#time-status').classList.remove('input-error');}catch(err){$('#time-status').textContent=err.message+' 기존 시간 선택은 유지합니다.';$('#time-status').classList.add('input-error');}});
$('#time-clear').addEventListener('click',()=>{$('#time-start').value='';$('#time-end').value='';updateTime({start:null,end:null});$('#time-status').classList.remove('input-error');});
$('#load-log-demo').addEventListener('click',async()=>{if(busy)return;try{const r=await fetch('record-examples/log-preview.json');if(!r.ok)throw Error('가상 로그 예제를 불러올 수 없습니다.');load(await r.text(),'log-preview.json');}catch(e){status(e.message,true);}});
async function loadFarm(autoRun=false){if(busy)return;try{const r=await fetch('record-examples/farm100.json');if(!r.ok)throw Error('Farm 실제 관측 파일을 불러올 수 없습니다.');const text=await r.text();const m=await fetch('record-examples/farm100-selection.json');if(!m.ok||await hash(text)!==(await m.json()).sample_sha256)throw Error('Farm100 파일 해시 검증 실패');load(text,'farm100.json');if(autoRun&&input.length)await analyzeLoaded();}catch(e){status(e.message,true);}}
$('#load-farm').addEventListener('click',()=>loadFarm());
// Default demo starts with separate-source logs; no inference before the user starts.


for(const channel of ['e1','e2'])document.querySelector('#load-'+channel)?.addEventListener('click',async()=>{
 if(busy)return;try{const r=await fetch('record-examples/'+channel+'-heldout.json');if(!r.ok)throw Error('HIDS 예제 로드 실패');load(await r.text(),channel+'-heldout.json');}catch(e){status(e.message,true);}
});

async function loadThree(){
 if(busy)return;try{const r=await fetch('record-examples/demo-logs.json',{cache:'no-store'});if(!r.ok)throw Error('예시 로그 로드 실패');load(await r.text(),'demo-logs.json');}catch(e){status(e.message,true);}
}
document.querySelector('#load-three')?.addEventListener('click',loadThree);
function renderDemoLogs(observations){
 const root=document.querySelector('#demo-raw-logs');if(!root)return;root.replaceChildren();
 for(const [key,title] of [['nids','NIDS · 네트워크 통신'],['hids','E1 · 호스트 내부'],['equipment','E2 · 설비 상태']]){
  const records=observations.filter(o=>o[key]);const box=make('article',undefined,'demo-log-column');box.append(make('h3',title),make('p',records.length+'개 예시 기록'));const scroll=make('div',undefined,'demo-log-scroll');
  for(const o of records){const entry=make('div',undefined,'demo-log-record');entry.append(make('strong',o.observation_id),make('small',o.observed_at),make('p',o.scenario_note??'예시 관측'),make('pre',JSON.stringify(o[key],null,2)));scroll.append(entry);}
  box.append(scroll);root.append(box);
 }
}
loadThree();
