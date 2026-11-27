import {validateOutputResult} from './output-result.js';
import {DEVICES,SCENARIOS,buildScenarioResult,visualTargets} from './scenarios.js';

const $=s=>document.querySelector(s);
const LABELS={attack_suspected:'공격 의심',no_attack_alarm:'공격 경보 없음',insufficient_evidence:'판단 보류'};
let selected='normal',current=null,scenarioContext=null,currentIndex=0,runToken=0,history=[];
const icon=name=>`<svg aria-hidden="true"><use href="#i-${name}"/></svg>`;
const element=(tag,text,className)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(className)e.className=className;return e;};

for(const scenario of SCENARIOS){
 const button=element('button',undefined,'scenario-card');button.type='button';button.dataset.scenario=scenario.id;
 button.innerHTML=icon(scenario.icon);button.append(element('strong',scenario.title),element('small',scenario.subtitle));button.addEventListener('click',()=>selectScenario(scenario.id));$('#scenario-grid').append(button);
}
for(const [key,device] of Object.entries(DEVICES)){
 const button=element('button',undefined,'device '+key);button.type='button';button.dataset.device=key;button.setAttribute('aria-label',device.name+' 상세');
 const emblem=element('span',undefined,'device-emblem');emblem.innerHTML=icon(device.icon);emblem.append(element('i',undefined,'indicator'));
 button.append(emblem,element('strong',device.name),element('small',device.id));button.addEventListener('click',()=>inspectDevice(key));$('#devices').append(button);
}
$('.crop-grid').innerHTML=Array.from({length:24},()=>'<span>♧</span>').join('');

function notice(text,error=false){$('#file-status span').textContent=text;$('#file-status').classList.toggle('error',error);}
function paintProcess(labels,completed=-1,active=-1){
 $('#process-list').replaceChildren(...labels.map((label,index)=>{const li=element('li');if(index<=completed)li.classList.add('done');if(index===active)li.classList.add('active');li.append(element('span',index<=completed?'✓':String(index+1).padStart(2,'0'),'step-dot'),element('span',label));return li;}));
}
function resetResult(){
 current=null;scenarioContext=null;currentIndex=0;$('#report-button').disabled=true;$('#verdict').classList.remove('danger','pending');$('#final-label').textContent='분석을 기다리고 있어요';$('#verdict-description').textContent='실제 공격 없이, 선택한 시나리오의 예시 점수를 확인합니다.';
 $('#final-score').textContent='—';$('#threshold-label').textContent='기준 —';$('#combined-fill').style.width='0%';$('#threshold-marker').hidden=true;$('#final-policy').textContent='설명용 예시: NIDS 60% · HIDS 40% · 기준 0.60';$('#source-badge').textContent='대기';$('#verdict-symbol').innerHTML=icon('info');
 for(const mod of ['nids','hids']){$('#'+mod+'-score').textContent='—';$('#'+mod+'-fill').style.width='0%';$('#'+mod+'-evidence').textContent=mod==='nids'?'패킷·flow의 통신 특성을 분석합니다.':'선언한 장비 내부 지표를 분석합니다.';}
 document.querySelectorAll('.device').forEach(d=>d.classList.remove('alert','clear','pending'));$('#network-edges').classList.remove('alert-path');$('#map-status').classList.remove('running');$('#map-status').lastChild.textContent='관측 대기';
 $('#result-case-bar').hidden=true;
}
function selectScenario(id){
 const scenario=SCENARIOS.find(s=>s.id===id);if(!scenario)return;
 selected=id;runToken++;$('#run-button').disabled=false;$('#run-button span').textContent='예시 재생';resetResult();
 document.querySelectorAll('.scenario-card').forEach(b=>{const on=b.dataset.scenario===id;b.classList.toggle('selected',on);b.setAttribute('aria-pressed',String(on));});
 $('#scenario-title').textContent=scenario.title;$('#scenario-story').textContent=scenario.story;$('#scenario-category').textContent=scenario.category;$('#mode-badge').textContent='가상 시나리오 데모';$('#process-state').textContent='재생 대기';paintProcess(scenario.steps);
 $('#mapping-note').textContent='구성도는 가상 자산입니다. 경고 표시만으로 실제 감염 위치나 고장 원인을 확정할 수 없습니다.';
 $('#recommendation').replaceChildren(element('strong','확인할 내용'),element('p','결과가 나오면 담당자가 추가로 확인할 항목을 보여줍니다.'));
 notice('아래 시나리오는 미리 정한 예시 점수로 동작합니다. 실제 공격·실시간 모델 추론·통합 성능 실험이 아닙니다.');
}
function inspectDevice(key){
 const device=DEVICES[key];document.querySelectorAll('.device').forEach(d=>d.classList.toggle('selected',d.dataset.device===key));
 $('#device-name').textContent=device.name+' · '+device.id;$('#device-kind').textContent=device.kind;$('#device-description').textContent=device.description;
}
function snapshot(result,row){
 const value={contract_version:result.contract_version,evaluation_id:result.evaluation_id,final_results:[structuredClone(row)]};
 if(typeof result.demo_only==='boolean')value.demo_only=result.demo_only;
 if(typeof result.policy_sha256==='string')value.policy_sha256=result.policy_sha256;
 return value;
}
function recordCase(){
 const row=current.final_results[currentIndex];history.unshift({result:snapshot(current,row),scenarioId:scenarioContext?.id||null,title:scenarioContext?.title||row.event_id});history=history.slice(0,20);renderHistory();
}
function renderHistory(){
 $('#empty-history').hidden=history.length>0;$('#history-table-wrap').hidden=!history.length;$('#clear-history').disabled=!history.length;
 $('#history-body').replaceChildren(...history.map((item,index)=>{
  const row=item.result.final_results[0],tr=element('tr');tr.append(element('td',String(history.length-index).padStart(2,'0')),element('td',item.title.slice(0,80)),element('td',item.result.demo_only===true?'예시 · 실험 아님':'불러온 결과'));
  tr.append(element('td',[row.evidence.nids.attack_score,row.evidence.hids.attack_score].map(s=>s===null?'없음':s.toFixed(3)).join(' / ')));
  const td=element('td');td.append(element('span',LABELS[row.final_label],'result-pill '+(row.attack_detected===true?'attack':row.attack_detected===null?'hold':'')));tr.append(td);
  const action=element('td'),button=element('button','보기','button ghost');button.addEventListener('click',()=>{loadResult(item.result,item.scenarioId?SCENARIOS.find(s=>s.id===item.scenarioId):null,false);$('#verdict').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'center'});});action.append(button);tr.append(action);return tr;
 }));
}
function renderResult(){
 const row=current.final_results[currentIndex],demo=current.demo_only===true;
 $('#report-button').disabled=false;$('#final-label').textContent=LABELS[row.final_label];$('#verdict').classList.toggle('danger',row.attack_detected===true);$('#verdict').classList.toggle('pending',row.attack_detected===null);
 $('#verdict-symbol').innerHTML=icon(row.attack_detected===false?'check':row.attack_detected===true?'network':'unplug');
 $('#verdict-description').textContent=row.attack_detected===true?'두 관측의 가중 점수가 최종 경고 기준 이상입니다.':row.attack_detected===false?'최종 점수가 경고 기준보다 낮습니다. 모든 위험이 없다는 뜻은 아닙니다.':'필요한 관측이 없거나 유효하지 않아 최종 판단을 내리지 않습니다.';
 $('#final-score').textContent=row.combined_score===null?'—':row.combined_score.toFixed(3);$('#threshold-label').textContent='기준 '+row.threshold.toFixed(2);$('#combined-fill').style.width=(row.combined_score??0)*100+'%';$('#threshold-marker').hidden=row.combined_score===null;$('#threshold-marker').style.left=row.threshold*100+'%';
 $('#final-policy').textContent=`NIDS ${(row.weights.nids*100).toFixed(0)}% · HIDS ${(row.weights.hids*100).toFixed(0)}% · ${demo?'설명용 비중·기준':'파일에 저장된 비중·기준'}`;
 $('#source-badge').textContent=demo?'예시 결과':'불러온 결과';$('#mode-badge').textContent=demo?'가상 시나리오 데모':'저장된 결과 보기';
 for(const mod of ['nids','hids']){const value=row.evidence[mod];$('#'+mod+'-score').textContent=value.status==='ok'?value.attack_score.toFixed(3):'없음';$('#'+mod+'-fill').style.width=(value.attack_score??0)*100+'%';$('#'+mod+'-evidence').textContent=value.status==='ok'?`${demo?'예시 점수':'저장된 점수'} · 공격 유형 ${value.attack_type||'미제공'}`:`${({unavailable:'관측 없음',invalid_input:'필수 입력 오류',error:'실행 오류'})[value.status]} · 정상으로 대체하지 않음`;}
 const targets=visualTargets(current,scenarioContext);
 document.querySelectorAll('.device').forEach(d=>{const target=targets.includes(d.dataset.device);d.classList.toggle('alert',target&&row.attack_detected===true);d.classList.toggle('pending',target&&row.attack_detected===null);d.classList.toggle('clear',Boolean(demo&&scenarioContext&&row.attack_detected===false&&['gateway','server'].includes(d.dataset.device)));});
 $('#network-edges').classList.toggle('alert-path',Boolean(targets.length&&row.attack_detected===true));$('#map-status').classList.remove('running');$('#map-status').lastChild.textContent=demo?'예시 재생 완료':'선택 사례 결과';
 $('#mapping-note').textContent=targets.length?'경고 위치는 이 가상 시나리오에 지정한 설명용 대상입니다. 실제 감염 장비를 모델이 식별한 결과가 아닙니다.':scenarioContext?'가상 구성도입니다. 경고가 없다는 결과만으로 모든 장비의 정상 상태를 보장하지 않습니다.':'장비 연결 근거가 제공되지 않아 구성도의 특정 장비를 경고 대상으로 표시하지 않습니다.';
 const steps=scenarioContext?.steps||['저장 결과의 형식·사건ID 확인','두 점수와 비중·최종 판단 일관성 확인','선택한 사례의 결과 표시'];paintProcess(steps,2);$('#process-state').textContent=demo?'예시 확인 완료':'파일 확인 완료';
 const advice=scenarioContext?.advice||['원본 관측·모델·정책 버전과 실제 대상 연결을 확인하세요.','이 웹사이트의 형식 검사는 파일의 출처나 모델 성능을 독립 인증하지 않습니다.'];
 $('#recommendation').replaceChildren(element('strong','담당자가 추가로 확인할 내용'),element('p',advice.join(' ')));
}
function loadResult(result,scenario=null,addHistory=true){
 validateOutputResult(result);runToken++;current=result;scenarioContext=scenario;currentIndex=0;$('#run-button').disabled=false;$('#run-button span').textContent='예시 다시 재생';
 const select=$('#case-select');select.replaceChildren(...result.final_results.map((r,i)=>{const o=element('option',r.event_id.slice(0,120));o.value=String(i);return o;}));select.value='0';$('#result-case-bar').hidden=Boolean(scenario&&result.final_results.length===1);
 if(scenario){selected=scenario.id;$('#scenario-title').textContent=scenario.title;$('#scenario-story').textContent=scenario.story;$('#scenario-category').textContent=scenario.category;}
 else{$('#scenario-title').textContent='저장된 평가 사례';$('#scenario-category').textContent=result.demo_only===true?'가져온 예시':'파일 결과';$('#scenario-story').textContent='파일의 점수와 판단을 재생합니다. 실제 추론·공격 실행은 하지 않습니다.';}
 document.querySelectorAll('.scenario-card').forEach(b=>{const on=b.dataset.scenario===scenario?.id;b.classList.toggle('selected',on);b.setAttribute('aria-pressed',String(on));});
 notice(result.demo_only===true?'설명용 점수로 동작하는 예시입니다. 실제 모델의 탐지 결과나 최적 가중치가 아닙니다.':`${result.final_results.length.toLocaleString()}개 사례를 불러왔습니다. 형식·점수 계산 일관성만 확인했으며 파일 출처·모델 품질을 인증한 것은 아닙니다.`);
 renderResult();if(addHistory)recordCase();
}
async function play(){
 if(!scenarioContext&&current){selectScenario(selected);}
 const scenario=SCENARIOS.find(s=>s.id===selected),token=++runToken;
 resetResult();$('#run-button').disabled=true;$('#run-button span').textContent='예시 재생 중';$('#process-state').textContent='예시 재생 중';$('#map-status').classList.add('running');$('#map-status').lastChild.textContent='예시 재생 중';$('#final-label').textContent='관측을 살펴보고 있어요';
 const delay=matchMedia('(prefers-reduced-motion: reduce)').matches?20:480;
 for(let i=0;i<scenario.steps.length;i++){if(token!==runToken)return;paintProcess(scenario.steps,i-1,i);await new Promise(resolve=>setTimeout(resolve,delay));if(token!==runToken)return;}
 loadResult(buildScenarioResult(scenario.id),scenario,true);
}
function addDefinition(list,name,value){list.append(element('dt',name),element('dd',String(value)));}
function showReport(){
 if(!current)return;const row=current.final_results[currentIndex],demo=current.demo_only===true;
 const content=$('#report-content');content.replaceChildren();content.append(element('div',demo?'가상 시나리오 · 설명용 예시입니다. 실제 모델 실험이나 사고 보고서가 아닙니다.':'저장된 결과의 선택 사례입니다. 웹에서 출처와 실제 관측 연결을 독립 인증하지 않았습니다.','report-banner'),element('h3',scenarioContext?.title||'불러온 평가 사례','report-title'));
 const dl=element('dl',undefined,'report-kv');for(const [k,v] of [['평가 ID',current.evaluation_id],['사례 ID',row.event_id],['최종 판단',LABELS[row.final_label]],['가중 점수',row.combined_score===null?'판단 보류':row.combined_score.toFixed(4)],['최종 기준',row.threshold],['적용 비중',`NIDS ${row.weights.nids*100}% / HIDS ${row.weights.hids*100}%`]])addDefinition(dl,k,v);content.append(dl);
 for(const mod of ['nids','hids']){const x=row.evidence[mod],section=element('section',undefined,'report-section');section.append(element('h3',mod.toUpperCase()+' 관측'));const values=element('dl',undefined,'report-kv');for(const [k,v] of [['관측 ID',x.observation_id],['실행 상태',x.status],['공격 점수',x.attack_score===null?'없음':x.attack_score.toFixed(4)],['공격 유형',x.attack_type||'미제공']])addDefinition(values,k,v);section.append(values);content.append(section);}
 const section=element('section',undefined,'report-section');section.append(element('h3','추가 확인과 범위'));const ul=element('ul');for(const advice of scenarioContext?.advice||['원본·실행 모델·정책과 대상 장비 연결을 확인하세요.'])ul.append(element('li',advice));ul.append(element('li','자동 차단·고장 원인 확정·실제 감염 위치 판별은 수행하지 않습니다.'),element('li','공격 점수는 실제 사고 확률이 아닙니다.'));section.append(ul);content.append(section);$('#report-dialog').showModal();
}
$('#run-button').addEventListener('click',play);
$('#case-select').addEventListener('change',()=>{currentIndex=Number($('#case-select').value);renderResult();recordCase();});
$('#import-button').addEventListener('click',()=>$('#result-file').click());
$('#result-file').addEventListener('change',async event=>{const file=event.target.files[0];if(!file)return;try{if(file.size>30*1024*1024)throw new Error('파일은 30MB 이하여야 합니다.');loadResult(JSON.parse(await file.text()));}catch(error){notice('불러오기 실패: '+error.message+' 최종 통합 결과 JSON을 확인하세요.',true);}event.target.value='';});
$('#api-button').addEventListener('click',async()=>{try{const response=await fetch('/api/result',{signal:AbortSignal.timeout(7000)});if(!response.ok)throw new Error('연결된 로컬 결과가 없습니다. 파일로 불러올 수 있습니다.');loadResult(await response.json());}catch(error){notice(error.name==='TimeoutError'?'로컬 결과 연결 시간이 초과됐습니다.':error.message,true);}});
$('#report-button').addEventListener('click',showReport);$('#close-report').addEventListener('click',()=>$('#report-dialog').close());$('#print-button').addEventListener('click',()=>window.print());
$('#download-result').addEventListener('click',()=>{if(!current)return;const row=current.final_results[currentIndex],data=snapshot(current,row);const blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=element('a');a.href=url;a.download='onshil-result-'+row.event_id.replace(/[^a-zA-Z0-9_-]/g,'-').slice(0,60)+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('#clear-history').addEventListener('click',()=>{history=[];renderHistory();});
selectScenario('normal');
