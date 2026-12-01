import {DEVICES} from './devices.js';
import {scenariosForDevice,buildDeviceDemo} from './device-scenarios.js';
import {validateParallelReport} from './parallel-result.js';
const $=s=>document.querySelector(s);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const positions={temperature:[9.4,36.3],humidity:[9.4,67.7],irrigation:[27.2,36.3],ventilation:[27.2,67.7],switch:[41.2,49.2],gateway:[60.7,49.2],server:[86,49.2]};
const labels={trained:'학습 범주',limited:'제한적 관측',unsupported:'현재 입력 범위 밖',context:'참고 관측',baseline:'정상 기준 비교',pending:'실모델 검증 대기',unavailable:'관측 없음',error:'실행 오류'};
const verdicts={attack_suspected:'공격 의심',no_attack_alarm:'현재 공격 경보 없음',no_judgment:'이 관측은 판단 불가'};
let draftDevice='gateway',draftScenario='normal',activeFilter='전체',current=null;
function icon(name){const node=document.createElementNS('http://www.w3.org/2000/svg','svg'),use=document.createElementNS('http://www.w3.org/2000/svg','use');use.setAttribute('href','#i-'+name);node.append(use);node.setAttribute('aria-hidden','true');return node;}
for(const [key,d] of Object.entries(DEVICES)){
 const b=el('button',undefined,'device-node');b.type='button';b.dataset.device=key;b.style.setProperty('--x',positions[key][0]+'%');b.style.setProperty('--y',positions[key][1]+'%');b.setAttribute('aria-label',d.name+' 시나리오 선택');
 const emblem=el('span',undefined,'node-icon');emblem.append(icon(d.icon));b.append(emblem,el('strong',d.name),el('small',d.id));b.addEventListener('click',()=>openDevice(key));$('#device-nodes').append(b);
}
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
function clearMap(){document.querySelectorAll('.device-node').forEach(n=>{n.classList.remove('selected','scenario-target');n.querySelector('.target-label')?.remove();});document.querySelectorAll('.map-lines .active,.probe.active').forEach(n=>n.classList.remove('active'));}
function paintMap(r){
 clearMap();const node=document.querySelector(`[data-device="${r.device_id}"]`);node.classList.add('selected');
 if(r.scenario_id!=='normal'&&r.scenario_id!=='normal_burst'){node.classList.add('scenario-target');node.append(el('span','가상 시나리오 장치','target-label'));}
 if(r.highlight_nids){$('#nids-probe').classList.add('active');$('#edge-nids').classList.add('active');$('#edge-backbone').classList.add('active');$('#edge-'+r.device_id)?.classList.add('active');}
 if(r.highlight_hids){$('#hids-probe').classList.add('active');$('#edge-hids-'+r.device_id)?.classList.add('active');}
}
function kv(dl,name,value){dl.append(el('dt',name),el('dd',String(value)));}
function coverageCard(modality,c,r){
 const pending=['pending','unavailable','error'].includes(c.level),box=el('article',undefined,'coverage-card'+(pending?' pending':'')+(c.level==='unsupported'?' unsupported':''));box.dataset.modality=modality;
 const top=el('div',undefined,'card-top');top.append(el('h3',modality==='nids'?'NIDS · 네트워크':'HIDS · 호스트 내부'),el('span',labels[c.level],'level-label'));box.append(top,el('p',c.title,'card-title'));
 const dl=el('dl');kv(dl,'관측 위치',c.location);kv(dl,'확인 정보',c.evidence);kv(dl,'현재 근거',modality==='nids'?r.evidence_note:'지원 호스트와 실제 모델의 입력을 대조한 후 검증이 필요합니다.');kv(dl,'실행 여부','설명용 시나리오 · 모델 추론 미실행');box.append(dl);return box;
}
function banner(title,text){const n=$('#selection-banner');n.replaceChildren(icon('info'));const copy=el('div');copy.append(el('strong',title),el('p',text));n.append(copy);}
function showDemo(r){
 current={kind:'demo',value:r};paintMap(r);$('#empty-state').hidden=true;$('#file-status').hidden=true;$('#result-mode').textContent='관측 설계 데모';$('#report-button').disabled=false;
 $('#coverage-cards').replaceChildren(coverageCard('nids',r.nids,r),coverageCard('hids',r.hids,r));
 const note=$('#coverage-note');note.hidden=false;note.replaceChildren(el('strong','이 시나리오에서 알아둘 점'),el('p',r.limitation),el('p','모델이 실제로 공격을 탐지한 결과가 아닙니다. 지도 색상은 가정한 장치와 관측 후보를 설명합니다.'));
 banner(r.device_name+' · '+r.scenario_title,'표시된 관측 후보를 확인하고 아래에서 NIDS·HIDS의 근거와 한계를 살펴보세요.');
}
function resultCard(c){
 const box=el('article',undefined,'coverage-card'+(c.state==='completed'?'':' pending')),top=el('div',undefined,'card-top');top.append(el('h3',c.modality.toUpperCase()),el('span',c.state==='completed'?'저장 결과':'관측 상태','level-label'));box.append(top);
 if(c.state!=='completed'){box.append(el('p',c.state==='error'?'분석 실행 오류':'관측 없음','card-title'),el('p',c.message));return box;}
 const select=el('select');select.setAttribute('aria-label',c.modality.toUpperCase()+' 관측 선택');c.observations.forEach((r,i)=>{const o=el('option',r.event_id);o.value=String(i);select.append(o);});box.append(select);const detail=el('div');box.append(detail);
 const update=()=>{const r=c.observations[select.selectedIndex];detail.replaceChildren(el('p',verdicts[r.individual_verdict],'card-title'));const dl=el('dl');kv(dl,'공격 점수',r.attack_score??'제공하지 않음');kv(dl,'개별 기준',c.policy.threshold);kv(dl,'유형',r.attack_type??'미제공');kv(dl,'상태',r.status);kv(dl,'출처',c.policy.source);kv(dl,'대상',c.policy.target);kv(dl,'관측 구간',c.policy.window);detail.append(dl);};select.addEventListener('change',update);update();return box;
}
function showReportData(value){
 validateParallelReport(value);current={kind:'report',value};clearMap();$('#empty-state').hidden=true;$('#file-status').hidden=true;$('#report-button').disabled=false;$('#result-mode').textContent=value.demo_only?'가상 점수 재생':'저장된 실행 결과';$('#coverage-cards').replaceChildren(...value.channels.map(resultCard));
 const note=$('#coverage-note');note.hidden=false;note.replaceChildren(el('strong','불러온 관측 보고서'),el('p','같은 사건 관계는 자동 추정하지 않습니다. 출처와 개별 기준을 각각 확인하세요. 지도에 감염 장비를 자동 지정하지 않습니다.'));
 banner('개별 실행 결과를 불러왔습니다',value.execution_mode+' · '+value.run_id);
}
$('#run-scenario').addEventListener('click',()=>{showDemo(buildDeviceDemo(draftDevice,draftScenario));$('#scenario-dialog').close();});
$('#close-scenarios').addEventListener('click',()=>$('#scenario-dialog').close());
$('#reset-button').addEventListener('click',()=>{current=null;clearMap();$('#coverage-cards').replaceChildren();$('#coverage-note').hidden=true;$('#empty-state').hidden=false;$('#file-status').hidden=true;$('#report-button').disabled=true;$('#result-mode').textContent='선택 대기';banner('구성도에서 장치를 선택하세요','센서, 제어기, 네트워크 장비마다 다른 시나리오를 제공합니다.');});
function error(message){$('#file-status').textContent=message;$('#file-status').hidden=false;}
$('#import-button').addEventListener('click',()=>$('#result-file').click());
$('#result-file').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>20*1024*1024)throw Error('20MB 이하 파일을 사용하세요.');const value=JSON.parse(await file.text());if(value.contract_version==='device-scenario-demo-v1'){if(value.demo_only!==true||value.model_execution!==false)throw Error('가상 시나리오 표시가 올바르지 않습니다.');showDemo(buildDeviceDemo(value.device_id,value.scenario_id));}else showReportData(value);}catch(err){error(err.message);}finally{e.target.value='';}});
$('#api-button').addEventListener('click',async()=>{try{if(!['localhost','127.0.0.1'].includes(location.hostname))throw Error('로컬 결과 연결은 로컬 뷰어에서 사용하세요. 배포 화면에서는 결과 파일을 불러오세요.');const r=await fetch('/api/result',{signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('연결된 결과가 없습니다.');showReportData(await r.json());}catch(err){error(err.message);}});
$('#report-button').addEventListener('click',()=>{
 if(!current)return;const p=$('#report-content');p.replaceChildren();
 if(current.kind==='demo'){
  const r=current.value;p.append(el('p','가상 시나리오·관측 설계 보고서 · 모델 추론 미실행'),el('h3',r.device_name+' · '+r.scenario_title),el('p',r.story));
  for(const m of ['nids','hids']){const c=r[m],s=el('section',undefined,'report-block');s.append(el('h3',m.toUpperCase()+' · '+labels[c.level]),el('p',c.title),el('p','관측 위치: '+c.location),el('p','확인 정보: '+c.evidence));p.append(s);}p.append(el('p',r.evidence_note),el('p','한계: '+r.limitation));
 }else{
  const r=current.value;p.append(el('p',r.demo_only?'가상 점수 재생 보고서':'저장된 개별 실행 결과 보고서'),el('p','실행: '+r.execution_mode+' · '+r.run_id));
  for(const c of r.channels){const s=el('section',undefined,'report-block');s.append(el('h3',c.modality.toUpperCase()),el('p','상태: '+c.state));if(c.state==='completed'){s.append(el('p','출처: '+c.policy.source+' / 대상: '+c.policy.target+' / 구간: '+c.policy.window),el('p','개별 기준: '+c.policy.threshold));for(const row of c.observations)s.append(el('p',`${row.event_id} · ${row.observation_id} · ${verdicts[row.individual_verdict]} · 점수 ${row.attack_score??'없음'} · 유형 ${row.attack_type??'미제공'} · 상태 ${row.status}`));}else s.append(el('p',c.message));p.append(s);}
 }
 p.append(el('p','자동 공격·차단·센서 고장 원인 진단은 수행하지 않습니다. 두 IDS 점수는 합산하지 않습니다.'));$('#report-dialog').showModal();
});
$('#close-report').addEventListener('click',()=>$('#report-dialog').close());$('#print-button').addEventListener('click',()=>window.print());
$('#download-result').addEventListener('click',()=>{if(!current)return;const url=URL.createObjectURL(new Blob([JSON.stringify(current.value,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download=current.kind==='demo'?'smartfarm-device-scenario.json':'smartfarm-parallel-observation.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});
