import {hidsText} from './hids-runtime.js?v=hids-final-v2';
import {DEVICES} from './devices.js';
import {scenariosForDevice,buildDeviceDemo} from './device-scenarios.js';
import {validateParallelReport,parallelReportSections} from './parallel-result.js';
import {replayForScenario,replayOutcome} from './model-replay.js';
import {summarizeLiveNIDS} from './live-map.js';
import {attachMapWiring} from './map-wiring.js';
import {downloadReportPDF} from './report-pdf.js';
import {renderLiveReport} from './plain-report.js?v=fictional-demo-v1';
import {frameExistingReport} from './report-layout.js';
import {createMonitor,nidsState,monitoringSections} from './monitoring.js';
const $=s=>document.querySelector(s);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const positions={temperature:[9.4,36.3],humidity:[9.4,67.7],irrigation:[27.2,36.3],ventilation:[27.2,67.7],switch:[41.2,49.2],gateway:[60.7,49.2],server:[86,49.2]};
const labels={trained:'학습 범주',limited:'제한적 관측',unsupported:'현재 입력 범위 밖',context:'참고 관측',baseline:'정상 기준 비교',pending:'실모델 검증 대기',unavailable:'관측 없음',error:'실행 오류'};
const verdicts={attack_suspected:'공격 의심',no_attack_alarm:'현재 공격 경보 없음',no_judgment:'이 관측은 판단 불가'};
const monitor=createMonitor();
let draftDevice='gateway',draftScenario='normal',activeFilter='전체',current=null;
function icon(name){const node=document.createElementNS('http://www.w3.org/2000/svg','svg'),use=document.createElementNS('http://www.w3.org/2000/svg','use');use.setAttribute('href','#i-'+name);node.append(use);node.setAttribute('aria-hidden','true');return node;}
for(const [key,d] of Object.entries(DEVICES)){
 const b=el('button',undefined,'device-node');b.type='button';b.dataset.device=key;b.style.setProperty('--x',positions[key][0]+'%');b.style.setProperty('--y',positions[key][1]+'%');b.setAttribute('aria-label',d.name+' 최근 관측 확인');
 const emblem=el('span',undefined,'node-icon');emblem.append(icon(d.icon));b.append(emblem,el('strong',d.name),el('small',d.id));b.addEventListener('click',()=>$('#scenario-mode').checked?openDevice(key):selectMonitoredDevice(key));$('#device-nodes').append(b);
}
attachMapWiring();
function openDevice(key){
 draftDevice=key;activeFilter='전체';draftScenario='normal';const d=DEVICES[key];$('#scenario-dialog-title').textContent=d.name+' · 시나리오 선택';$('#device-description').textContent=d.description;
 const categories=['전체',...new Set(scenariosForDevice(key).map(s=>s.category))];$('#scenario-filters').replaceChildren(...categories.map(name=>{const b=el('button',name,'filter-chip');b.type='button';b.addEventListener('click',()=>{activeFilter=name;const visible=visibleScenarios();if(!visible.some(s=>s.id===draftScenario))draftScenario=visible[0].id;renderOptions();});return b;}));renderOptions();$('#scenario-dialog').showModal();
}
function visibleScenarios(){return scenariosForDevice(draftDevice).filter(s=>activeFilter==='전체'||s.category===activeFilter);}
function renderOptions(){
 for(const b of $('#scenario-filters').children){b.classList.toggle('active',b.textContent===activeFilter);b.setAttribute('aria-pressed',String(b.textContent===activeFilter));}
 $('#scenario-options').replaceChildren(...visibleScenarios().map(s=>{const b=el('button',undefined,'attack-option');b.type='button';b.dataset.scenario=s.id;b.classList.toggle('selected',s.id===draftScenario);b.setAttribute('aria-pressed',String(s.id===draftScenario));b.append(el('strong',s.title),el('small',s.kind==='trained'?'NIDS 학습 범주':s.kind==='unsupported'?'현재 입력으로 직접 판별 불가':s.category));b.addEventListener('click',()=>{draftScenario=s.id;renderOptions();});return b;}));
 const r=buildDeviceDemo(draftDevice,draftScenario);$('#preview-title').textContent=r.scenario_title;$('#preview-story').textContent=r.story;$('#preview-scope').textContent=r.limitation;
}
function clearMap(){document.querySelectorAll('.device-node').forEach(n=>{n.classList.remove('selected','scenario-target','live-alert','live-clear','live-unknown');n.querySelector('.target-label')?.remove();});document.querySelectorAll('.map-lines .active,.probe.active,.signal-alert,.signal-clear,.signal-unknown').forEach(n=>n.classList.remove('active','signal-alert','signal-clear','signal-unknown'));$('#map-status')?.remove();$('#map-caption').textContent='장치 선택 시나리오의 경로·색상은 관측 후보를 설명합니다.';}
function raiseActiveWires(){document.querySelectorAll('.map-lines path.active').forEach(path=>path.parentNode.append(path));}
function paintMap(r){
 clearMap();const node=document.querySelector(`[data-device="${r.device_id}"]`);node.classList.add('selected');
 if(r.scenario_id!=='normal'&&r.scenario_id!=='normal_burst'){node.classList.add('scenario-target');node.append(el('span','가상 시나리오 장치','target-label'));}
 if(r.highlight_nids){$('#nids-probe').classList.add('active');$('#edge-nids').classList.add('active');$('#edge-nids-analysis').classList.add('active');$('#edge-backbone').classList.add('active');$('#edge-'+r.device_id)?.classList.add('active');}
 if(r.highlight_hids){$('#hids-probe').classList.add('active');$('#edge-hids-'+r.device_id)?.classList.add('active');}
 raiseActiveWires();
}
function kv(dl,name,value){dl.append(el('dt',name),el('dd',String(value)));}
function coverageCard(modality,c,r){
 const pending=['pending','unavailable','error'].includes(c.level),box=el('article',undefined,'coverage-card'+(pending?' pending':'')+(c.level==='unsupported'?' unsupported':''));box.dataset.modality=modality;
 const top=el('div',undefined,'card-top');top.append(el('h3',modality==='nids'?'NIDS · 네트워크':'HIDS · 호스트 내부'),el('span',labels[c.level],'level-label'));box.append(top,el('p',c.title,'card-title'));
 const sample=modality==='nids'?replayForScenario(r):null;
 const dl=el('dl');kv(dl,'관측 위치',c.location);kv(dl,'확인 정보',c.evidence);kv(dl,'현재 근거',modality==='nids'?r.evidence_note:'지원 호스트와 실제 모델의 입력을 대조한 후 검증이 필요합니다.');
 if(sample){kv(dl,'표본 판정',replayOutcome(sample)+' · 추정 유형 '+(sample.attack_type??'없음'));kv(dl,'공격 점수',sample.attack_score.toFixed(6)+' / 기준 '+sample.threshold.toFixed(6));}
 kv(dl,'실행 여부',sample?'고정 모델의 공개 표본 추론 결과 재생':modality==='hids'?'HIDS 실모델 미연결':'해당 상황의 실제 모델 표본 없음');box.append(dl);return box;
}
function showModelReplay(r){
 const box=$('#model-demo'),sample=replayForScenario(r);box.hidden=false;box.replaceChildren(el('p','HOW OUR MODEL IS USED','eyebrow'),el('h3','우리 모델은 이렇게 쓰입니다'));
 const steps=el('div',undefined,'model-steps');for(const [title,text] of [['관측 자료','실제 운영에서는 통신을 수집해 13개 수치를 추출합니다.'],['고정 NIDS','A가 정상·공격을 판정하고, 공격이면 A·B가 유형을 분류합니다.'],['화면·보고서','점수와 추정 유형을 보여줍니다. HIDS 결과는 별도로 나란히 표시합니다.']]){const step=el('div');step.append(el('strong',title),el('p',text));steps.append(step);}box.append(steps);
 if(!sample){box.append(el('p','이 선택에는 대응하는 실행 표본이 없습니다. 위에는 관측 가능한 정보와 한계만 표시합니다.','replay-unavailable'));return;}
 const panel=el('div',undefined,'replay-result');panel.append(el('span','실제 추론 기록 · 공개 표본 재생','level-label'),el('h4',replayOutcome(sample)),el('p','공격 점수 '+sample.attack_score.toFixed(6)+' · 추정 유형 '+(sample.attack_type??'없음')));
 const comparison=el('p','원본 정답: '+sample.source_label+' / 모델 출력: '+sample.predicted_label,'replay-comparison');panel.append(comparison,el('p',sample.mapping_note));box.append(panel);
 const details=el('details'),summary=el('summary','모델에 들어간 13개 수치와 표본 출처 보기');details.append(summary);const table=el('table');table.className='input-table';const head=el('tr');head.append(el('th','입력 피처'),el('th','값'));table.append(head);for(const [key,value] of Object.entries(sample.inputs)){const row=el('tr');row.append(el('td',key),el('td',String(value)));table.append(row);}details.append(table,el('p',sample.source+' · '+sample.split+' · '+sample.sample_id),el('p','선택 규칙: 정답 범주·프로토콜별 ID 순 첫 표본. 예측 성공 여부로 고르지 않았습니다.'),el('p','모델 식별: '+sample.system_sha256));box.append(details,el('p','장치·공격 선택은 설명과 예시 표본을 바꿉니다. 모델 입력에는 선택한 공격명·정답·장치명이 들어가지 않습니다. 브라우저에서 새 공격을 실행하거나 실시간 추론하는 기능은 아닙니다.','replay-disclaimer'));
}
function banner(title,text){const n=$('#selection-banner');n.replaceChildren(icon('info'));const copy=el('div');copy.append(el('strong',title),el('p',text));n.append(copy);}
function showDemo(r){
 current={kind:'demo',value:r};paintMap(r);$('#empty-state').hidden=true;$('#file-status').hidden=true;$('#result-mode').textContent='관측 설계 데모';$('#report-button').disabled=false;
 $('#coverage-cards').replaceChildren(coverageCard('nids',r.nids,r),coverageCard('hids',r.hids,r));
 showModelReplay(r);
 const note=$('#coverage-note');note.hidden=false;note.replaceChildren(el('strong','이 시나리오에서 알아둘 점'),el('p',r.limitation),el('p','지도 색상은 가정한 장치와 관측 후보입니다. 아래 공개 표본 판정과 실제 스마트팜 장치의 감염 여부는 구분합니다.'));
 banner(r.device_name+' · '+r.scenario_title,'표시된 관측 후보를 확인하고 아래에서 NIDS·HIDS의 근거와 한계를 살펴보세요.');
}
function resultCard(c){
 const box=el('article',undefined,'coverage-card'+(c.state==='completed'?'':' pending')),top=el('div',undefined,'card-top');top.append(el('h3',c.modality.toUpperCase()),el('span',c.state==='completed'?'저장 결과':'관측 상태','level-label'));box.append(top);
 if(c.state!=='completed'){box.append(el('p',c.state==='error'?'분석 실행 오류':'관측 없음','card-title'),el('p',c.message));return box;}
 const select=el('select');select.setAttribute('aria-label',c.modality.toUpperCase()+' 관측 선택');c.observations.forEach((r,i)=>{const o=el('option',r.event_id);o.value=String(i);select.append(o);});box.append(select);const detail=el('div');box.append(detail);
 const update=()=>{const r=c.observations[select.selectedIndex];detail.replaceChildren(el('p',verdicts[r.individual_verdict],'card-title'));const dl=el('dl');kv(dl,'공격 점수',r.attack_score??'제공하지 않음');kv(dl,'개별 기준',c.policy.threshold);kv(dl,'유형',r.attack_type??'미제공');kv(dl,'상태',r.status);kv(dl,'출처',c.policy.source);kv(dl,'대상',c.policy.target);kv(dl,'관측 구간',c.policy.window);detail.append(dl);};select.addEventListener('change',update);update();return box;
}
function showReportData(value){
 $('#model-demo').hidden=true;
 validateParallelReport(value);current={kind:'report',value};clearMap();$('#empty-state').hidden=true;$('#file-status').hidden=true;$('#report-button').disabled=false;$('#result-mode').textContent=value.demo_only?'가상 점수 재생':'저장된 실행 결과';$('#coverage-cards').replaceChildren(...value.channels.map(resultCard));
 $('#selected-record-label').textContent='실행 ID: '+value.run_id;
 const note=$('#coverage-note');note.hidden=false;note.replaceChildren(el('strong','불러온 관측 보고서'),el('p','같은 사건 관계는 자동 추정하지 않습니다. 출처와 개별 기준을 각각 확인하세요. 지도에 감염 장비를 자동 지정하지 않습니다.'));
 banner('개별 실행 결과를 불러왔습니다',value.execution_mode+' · '+value.run_id);
 $('#results').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});
}
function showLiveResult(r){
 const summary=summarizeLiveNIDS(r,r.display_binding?.device_id);current={kind:'live',value:r};clearMap();paintMonitoredDevices();
 const node=document.querySelector(`[data-device="${summary.device_id}"]`),signal=summary.mode==='alert'?'alert':summary.mode==='no_alarm'?'clear':'unknown';node.classList.add('selected');
 const text=r.records[0].status==='unavailable'?'NIDS 관측 없음':summary.mode==='alert'?`NIDS 경보 ${summary.alarms}건`:summary.mode==='no_alarm'?'공격 경보 없음':'입력 확인 필요';
 if(summary.total>summary.invalid){for(const selector of ['#nids-probe','#edge-nids','#edge-nids-analysis','#edge-'+summary.device_id])$(selector)?.classList.add('active','signal-'+signal);if(summary.device_id==='server')$('#edge-gateway')?.classList.add('active','signal-'+signal);}
 raiseActiveWires();
 const mapStatus=el('div',undefined,'map-run-status '+signal);mapStatus.id='map-status';mapStatus.setAttribute('role','status');mapStatus.append(el('strong',summary.device_name+' · '+text),el('span',`입력 ${summary.total}건 · 보류 ${summary.invalid}건 · 관측의 장치 ID로 연결`));$('#farm-map').append(mapStatus);
 $('#map-caption').textContent='장치 색상은 수신 이력에서 각 장치의 최근 관측입니다. 선택한 과거 관측은 아래 결과에 표시합니다. 경보 없음은 이전 경보 해결을 뜻하지 않습니다. E1·E2 개별 카드 확인 · 자동 수집 미연결.';
 $('#empty-state').hidden=true;$('#file-status').hidden=true;$('#model-demo').hidden=true;$('#report-button').disabled=false;$('#result-mode').textContent='입력 데이터 실제 분석';
 const nids=el('article',undefined,'coverage-card live-'+signal),top=el('div',undefined,'card-top');top.append(el('h3',r.execution_mode==='browser_live_inference'?'NIDS · 실제 실행 결과':'NIDS · 미실행'),el('span',text,'level-label'));nids.append(top,el('p',summary.device_name+'에 연결한 입력','card-title'));
 const dl=el('dl');kv(dl,'장치 ID',r.observation.device_id);kv(dl,'관측 시간',r.observation.observed_at);kv(dl,'수신 시간',r.received_at??'미제공');kv(dl,'경보 기록',`${summary.alarms} / ${summary.total}건`);kv(dl,'최대 개별 점수',summary.max_score===null?'없음':summary.max_score.toFixed(6));kv(dl,'추정 유형',summary.attack_types.join(', ')||'없음');kv(dl,'개별 기준',r.execution_mode==='browser_live_inference'?r.threshold.toFixed(6):'미실행');kv(dl,'처리 상태',`경보 없음 ${summary.no_alarm}건 · 보류 ${summary.invalid}건`);nids.append(dl);
 const select=el('select');select.setAttribute('aria-label','구성도 NIDS 기록 선택');r.records.forEach((row,i)=>{const option=el('option',row.row_id);option.value=String(i);select.append(option);});nids.append(select);const detail=el('p',undefined,'live-record-detail');nids.append(detail);
 const update=()=>{const row=r.records[select.selectedIndex];detail.textContent=row.status!=='ok'?`${row.row_id} · 판정 보류 · ${row.reason??row.status}`:`${row.row_id} · 점수 ${row.attack_score.toFixed(6)} · ${row.attack_score>=r.threshold?'공격 의심':'경보 없음'} · 추정 유형 ${row.attack_type??'없음'}`;};select.addEventListener('change',update);update();
 const hids=el('article',undefined,'coverage-card pending');hids.append(el('h3','E1 · 호스트 IDS'),el('p',r.hids_result?hidsText(r.hids_result):r.observation?.hids?'호스트 입력은 있으나 HIDS 실행 모델이 연결되지 않았습니다.':'호스트 관측 없음 · 이번 관측에는 호스트 지표가 없어 HIDS 점수를 표시하지 않습니다.'));
 const equipment=el('article',undefined,'coverage-card pending');equipment.append(el('h3','E2 · 설비 IDS'),el('p',r.equipment_result?hidsText(r.equipment_result):r.observation?.equipment?'설비 기록은 있으나 설비 상태 모델이 연결되지 않았습니다.':'이번 관측에는 설비 기록이 없습니다. 물리 설비 상태를 정상으로 판단하지 않습니다.'));$('#coverage-cards').replaceChildren(nids,hids,equipment);$('#coverage-note').hidden=false;$('#coverage-note').replaceChildren(el('strong','장치 연결의 의미'),el('p',`입력의 장치 ID를 통해 ${summary.device_name}에 연결했습니다. 장치명·target은 모델 입력에서 제외합니다. 가상 샘플의 위치 정보는 시연용 메타데이터입니다.`));
 banner(summary.device_name+' · '+text,'실제 NIDS 결과를 구성도에 연결했습니다. 빨간색은 모델 경보이며 실제 감염 확정은 아닙니다.');
}
function paintMonitoredDevices(){
 const snap=monitor.snapshot();
 for(const [key,r] of Object.entries(snap.latest)){const node=document.querySelector(`[data-device="${key}"]`),state=nidsState(r);node.classList.add('live-'+state);node.querySelector('.target-label')?.remove();node.append(el('span',state==='alert'?'NIDS 경보':state==='clear'?'최근 관측 경보 없음':'NIDS 판단 불가','target-label'));node.title='관측 '+r.observation.observed_at+' / HIDS '+(r.hids_result?hidsText(r.hids_result):'관측 없음');}
 $('#map-caption').textContent='장치별 최근 관측의 NIDS 상태입니다. 미관측 장치는 회색입니다. E1·E2 결과는 개별 카드 확인 · 자동 수집 미연결 · 실제 감염/연결 상태를 확정하지 않습니다.';
}
function selectMonitoredDevice(key){
 const r=monitor.snapshot().latest[key];if(r){showLiveResult(r);return;}
 current=null;clearMap();paintMonitoredDevices();document.querySelector(`[data-device="${key}"]`).classList.add('selected');$('#empty-state').hidden=true;$('#model-demo').hidden=true;$('#report-button').disabled=true;$('#coverage-note').hidden=true;
 $('#coverage-cards').replaceChildren(...['NIDS · 네트워크','HIDS · 호스트 내부'].map(title=>{const box=el('article',undefined,'coverage-card pending');box.append(el('h3',title),el('p','이 장치의 수신 관측이 없습니다. 정상 판정이 아닙니다.'));return box;}));banner(DEVICES[key].name+' · 미관측','장치 ID가 포함된 관측을 전달하면 이 장치의 결과가 표시됩니다.');
}
function refreshMonitor(){
 const snap=monitor.snapshot(),alarms=snap.records.filter(r=>nidsState(r)==='alert').length;$('#monitor-count').textContent=`수신 관측 ${snap.records.length}건 · NIDS 경보 ${alarms}건`;$('#monitor-received').textContent=snap.records.length?'최근 수신 '+(snap.records.at(-1).received_at??'미제공'):'아직 수신한 관측이 없습니다';$('#monitor-report').disabled=!snap.records.length;
 const list=$('#monitor-history-list');list.replaceChildren();if(!snap.records.length){list.textContent='수신 이력이 없습니다.';return;}
 for(const r of [...snap.records].reverse()){const b=el('button',undefined,'monitor-event '+nidsState(r));b.type='button';b.append(el('strong',r.observation.device_id+' · '+(nidsState(r)==='alert'?'NIDS 공격 의심':nidsState(r)==='clear'?'NIDS 경보 없음':'NIDS 판단 불가')),el('span',r.observation.observation_id+' / 관측 '+r.observation.observed_at),el('small','HIDS '+(r.hids_result?hidsText(r.hids_result):'관측 없음')+' · '+(r.observation.synthetic?'가상 예제 · 실제 모델 처리':'수동 전달 · 출처 확인 별도')));b.addEventListener('click',()=>showLiveResult(r));list.append(b);}
}
$('#monitor-report').addEventListener('click',()=>{const snap=monitor.snapshot();if(!snap.records.length)return;current={kind:'monitoring',value:snap};$('#report-button').disabled=false;$('#report-button').click();});
$('#scenario-mode').addEventListener('change',()=>{if(!$('#scenario-mode').checked){clearMap();paintMonitoredDevices();const latest=monitor.snapshot().records.at(-1);if(latest)showLiveResult(latest);}});
paintMonitoredDevices();
window.addEventListener('nids-live-result',event=>{try{const added=monitor.add(event.detail);$('#scenario-mode').checked=false;refreshMonitor();showLiveResult(added?event.detail:monitor.snapshot().records.find(r=>r.observation.device_id===event.detail.observation.device_id&&r.observation.observation_id===event.detail.observation.observation_id));if(!added)banner('이미 수신한 관측입니다','같은 장치·관측 ID는 중복 집계하지 않습니다.');}catch(err){error(err.message);}});
window.addEventListener('nids-input-cleared',()=>{ /* Preparing another input never deletes monitoring history. */ });
$('#run-scenario').addEventListener('click',()=>{showDemo(buildDeviceDemo(draftDevice,draftScenario));$('#scenario-dialog').close();$('#results').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});});
$('#close-scenarios').addEventListener('click',()=>$('#scenario-dialog').close());
$('#reset-button').addEventListener('click',()=>{monitor.reset();refreshMonitor();$('#scenario-mode').checked=false;current=null;clearMap();$('#coverage-cards').replaceChildren();$('#model-demo').hidden=true;$('#coverage-note').hidden=true;$('#empty-state').hidden=false;$('#file-status').hidden=true;$('#report-button').disabled=true;$('#result-mode').textContent='선택 대기';banner('구성도에서 장치를 선택하세요','센서, 제어기, 네트워크 장비마다 다른 시나리오를 제공합니다.');});
function error(message){$('#file-status').textContent=message;$('#file-status').hidden=false;}
$('#import-button').addEventListener('click',()=>$('#result-file').click());
$('#result-file').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>20*1024*1024)throw Error('20MB 이하 파일을 사용하세요.');const value=JSON.parse(await file.text());if(value.contract_version==='device-scenario-demo-v1'){if(value.demo_only!==true||value.model_execution!==false)throw Error('가상 시나리오 표시가 올바르지 않습니다.');showDemo(buildDeviceDemo(value.device_id,value.scenario_id));}else showReportData(value);}catch(err){error(err.message);}finally{e.target.value='';}});
$('#api-button').addEventListener('click',async()=>{try{if(!['localhost','127.0.0.1'].includes(location.hostname))throw Error('로컬 결과 연결은 로컬 뷰어에서 사용하세요. 배포 화면에서는 결과 파일을 불러오세요.');const r=await fetch('/api/result',{signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('연결된 결과가 없습니다.');showReportData(await r.json());}catch(err){error(err.message);}});
$('#report-button').addEventListener('click',()=>{
 if(!current)return;$('#pdf-status').textContent='';const p=$('#report-content');p.replaceChildren();
 if(current.kind==='monitoring'){
  p.append(el('h3','스마트팜 모니터링 보고서'));for(const section of monitoringSections(current.value)){p.append(el('h3',section.title));for(const text of section.paragraphs)p.append(el('p',text));}
 }else if(current.kind==='demo'){
  const r=current.value;p.append(el('p','가상 장치 관측 설계 · 관련 공개 표본의 고정 모델 추론 기록'),el('h3',r.device_name+' · '+r.scenario_title),el('p',r.story));
  const sample=replayForScenario(r);if(sample)p.append(el('p',`${sample.source} / ${sample.sample_id} / 원본 정답 ${sample.source_label} / ${replayOutcome(sample)} / 점수 ${sample.attack_score} / 추정 유형 ${sample.attack_type??'없음'}`),el('p',sample.mapping_note));
  for(const m of ['nids','hids']){const c=r[m],s=el('section',undefined,'report-block');s.append(el('h3',m.toUpperCase()+' · '+labels[c.level]),el('p',c.title),el('p','관측 위치: '+c.location),el('p','확인 정보: '+c.evidence));p.append(s);}p.append(el('p',r.evidence_note),el('p','한계: '+r.limitation));
 }else if(current.kind==='live'){
  renderLiveReport(p,current.value);
 }else{
  for(const section of parallelReportSections(current.value)){const box=el('section',undefined,'report-block');box.append(el('h3',section.title));for(const text of section.paragraphs)box.append(el('p',text));p.append(box);}
 }
 if(current.kind!=='live'){p.append(el('p','자동 공격·차단·센서 고장 원인 진단은 수행하지 않습니다. 두 IDS 점수는 합산하지 않습니다.'));frameExistingReport(p,current.kind==='monitoring'?'모니터링 기록 보고서':current.kind==='demo'?'시나리오 관측 설계 보고서':'IDS 실행 결과 보고서');}$('#report-dialog').showModal();
});
$('#close-report').addEventListener('click',()=>$('#report-dialog').close());$('#print-button').addEventListener('click',()=>window.print());
$('#pdf-download').addEventListener('click',async()=>{const b=$('#pdf-download'),message=$('#pdf-status');b.disabled=true;message.textContent='PDF를 생성하고 있습니다…';try{await downloadReportPDF($('#report-content'));message.textContent='PDF 파일을 내려받았습니다.';}catch(err){message.textContent='PDF 저장 실패: '+err.message;}finally{b.disabled=false;}});
$('#download-result').addEventListener('click',()=>{if(!current)return;const value=current.kind==='demo'?{...current.value,recorded_public_prediction:replayForScenario(current.value)}:current.value;const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download=current.kind==='demo'?'smartfarm-device-scenario.json':current.kind==='live'?'nids-live-result.json':'smartfarm-parallel-observation.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});

// Selecting an analyzed record must not re-add it to monitoring history.
window.addEventListener('nids-record-selected',event=>{try{showLiveResult(event.detail);}catch(err){error(err.message);}});

window.addEventListener('nids-selection-cleared',()=>{current=null;$('#coverage-cards').replaceChildren();$('#coverage-note').hidden=true;$('#report-button').disabled=true;$('#result-mode').textContent='선택 시간대 관측 없음';$('#empty-state').hidden=false;banner('선택 시간대에 관측이 없습니다','다른 시간대를 선택하세요. 관측이 없는 것을 정상으로 판단하지 않습니다.');});
