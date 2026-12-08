import {validateParallelReport} from './parallel-result.js';
import {SCENARIOS,buildScenarioResult} from './parallel-scenarios.js';
import {DEVICES} from './devices.js';
const $=s=>document.querySelector(s);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const labels={attack_suspected:'공격 의심',no_attack_alarm:'현재 공격 경보 없음',no_judgment:'이 관측은 판단 불가'};
let selected='normal',current=null;
function notice(text,error=false){$('#file-status span').textContent=text;$('#file-status').classList.toggle('error',error);}
for(const [key,d] of Object.entries(DEVICES)){
 const b=el('button',undefined,'device '+key);b.type='button';b.setAttribute('aria-label',d.name+' 상세');
 const emblem=el('span',undefined,'device-emblem');emblem.innerHTML=`<svg aria-hidden="true"><use href="#i-${d.icon}"/></svg>`;
 b.append(emblem,el('strong',d.name),el('small',d.id));b.addEventListener('click',()=>{$('#device-name').textContent=d.name;$('#device-kind').textContent=d.kind;$('#device-description').textContent=d.description;});$('#devices').append(b);
}
$('.crop-grid').innerHTML=Array.from({length:24},()=>'<span>♧</span>').join('');
for(const s of SCENARIOS){const b=el('button',undefined,'scenario-card');b.type='button';b.dataset.scenario=s.id;b.append(el('strong',s.title),el('small',s.subtitle));b.addEventListener('click',()=>select(s.id));$('#scenario-grid').append(b);}
function select(id){selected=id;const s=SCENARIOS.find(s=>s.id===id);$('#scenario-name').textContent=s.title;$('#scenario-story').textContent=s.story;document.querySelectorAll('.scenario-card').forEach(b=>{b.classList.toggle('selected',b.dataset.scenario===id);b.setAttribute('aria-pressed',String(b.dataset.scenario===id));});}
function kv(dl,key,value){dl.append(el('dt',key),el('dd',value));}
function card(c){
 const box=el('article',undefined,'observation-card');box.dataset.modality=c.modality;box.append(el('h3',c.modality.toUpperCase()+' · '+(c.modality==='nids'?'네트워크':'호스트 내부')+' 관측'));
 if(c.state!=='completed'){box.classList.add('pending');box.append(el('p',c.state==='error'?'분석 실행 오류':'관측 없음','judgment'),el('p',c.message));return box;}
 const selectBox=el('select');selectBox.setAttribute('aria-label',c.modality.toUpperCase()+' 관측 선택');for(const r of c.observations){const o=el('option',r.event_id);o.value=r.observation_id;selectBox.append(o);}box.append(selectBox);
 const detail=el('div');box.append(detail);
 function show(){const r=c.observations[selectBox.selectedIndex];box.classList.remove('attack','clear','pending');box.classList.add(r.individual_verdict==='attack_suspected'?'attack':r.individual_verdict==='no_attack_alarm'?'clear':'pending');detail.replaceChildren(el('p',labels[r.individual_verdict],'judgment'));const dl=el('dl');kv(dl,'공격 점수',r.attack_score===null?'제공하지 않음':r.attack_score.toFixed(3));kv(dl,'개별 기준',String(c.policy.threshold));kv(dl,'유형',r.attack_type??'제공하지 않음');kv(dl,'입력 상태',r.status);kv(dl,'출처',c.policy.source);kv(dl,'관측 대상',c.policy.target);kv(dl,'관측 구간',c.policy.window);kv(dl,'관측 ID',r.observation_id);detail.append(dl);}
 selectBox.addEventListener('change',show);show();return box;
}
function load(value){
 validateParallelReport(value);current=value;$('#channels').replaceChildren(...value.channels.map(card));$('#report-button').disabled=false;
 $('#mode-badge').textContent=value.demo_only?'가상 시나리오':'저장된 개별 실행 결과';
 $('#run-state').textContent=value.channels.filter(c=>c.state==='completed').length+' / 2 관측 경로 결과 제공';
 $('#execution-info').textContent=(value.execution_mode==='parallel_commands'?'로컬 병렬 실행 결과':value.demo_only?'가상 예시 재생':'저장 결과 모음')+' · 실행 ID '+value.run_id;
 $('#source-info').textContent='두 관측은 각각의 출처와 개별 기준을 사용합니다. 동일 사건 관계와 결합 성능을 주장하지 않습니다.';
 $('#recommendations').replaceChildren(...['NIDS 경고: 정상 작업 일정과 원본 통신 기록을 확인합니다.','HIDS 경고: 해당 장비의 자원·프로세스·보안 로그를 확인합니다.','관측 누락·오류: 해당 경로의 수집·입력·실행 상태를 확인합니다.','원인 확정·자동 차단 없이 담당자에게 관측 근거를 전달합니다.'].map(t=>el('li',t)));
 $('#map-status').lastChild.textContent='설계 위치';$('#mapping-note').textContent='구성도는 관측 배치 설계입니다. 불러온 결과에서 실제 감염 위치를 자동 지정하지 않습니다.';
 notice(value.demo_only?'가상 관측 예시 · 실제 모델 실행·공격 시뮬레이션 아님':'불러온 개별 결과 · 실제 추론 여부와 출처는 실행 기록으로 확인하세요.');
}
$('#run-button').addEventListener('click',()=>load(buildScenarioResult(selected)));
$('#import-button').addEventListener('click',()=>$('#result-file').click());
$('#result-file').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>20*1024*1024)throw Error('20MB 이하 결과 파일을 사용하세요.');load(JSON.parse(await file.text()));}catch(err){notice(err.message,true);}finally{e.target.value='';}});
$('#api-button').addEventListener('click',async()=>{try{if(location.hostname!=='127.0.0.1'&&location.hostname!=='localhost')throw Error('로컬 결과 연결은 프로젝트의 로컬 뷰어에서 사용하세요. 배포 화면에서는 결과 JSON을 불러오세요.');const r=await fetch('/api/result',{signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('연결된 결과가 없습니다.');load(await r.json());}catch(err){notice(err.message,true);}});
$('#report-button').addEventListener('click',()=>{
 if(!current)return;const content=$('#report-content');content.replaceChildren(el('p',current.demo_only?'가상 관측 시연 보고서 · 실제 모델 성능 평가가 아닙니다.':'저장된 개별 추론 결과 보고서'),el('p','실행 ID: '+current.run_id),el('p','자료 관계: 동일 사건 연결 미주장 · 가중 최종 판정 없음'));
 for(const c of current.channels){const section=el('section',undefined,'report-observation');section.append(el('h3',c.modality.toUpperCase()),el('p','경로 상태: '+c.state));if(c.state==='completed'){section.append(el('p','출처: '+c.policy.source+' / 대상: '+c.policy.target+' / 구간: '+c.policy.window),el('p','개별 기준: '+c.policy.threshold+' / 근거: '+c.policy.threshold_reference));for(const r of c.observations)section.append(el('p',`${r.event_id} · ${r.observation_id} · ${labels[r.individual_verdict]} · 점수 ${r.attack_score??'없음'} · 유형 ${r.attack_type??'미제공'} · 상태 ${r.status}`));}else section.append(el('p',c.message));content.append(section);}
 content.append(el('p','점수는 실제 사고 확률이 아닙니다. 스마트팜 현장 피해 감소·원인 판별·통합 탐지 성능을 검증한 보고서가 아닙니다.'));$('#report-dialog').showModal();
});
$('#close-report').addEventListener('click',()=>$('#report-dialog').close());$('#print-button').addEventListener('click',()=>window.print());
$('#download-result').addEventListener('click',()=>{if(!current)return;const url=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='smartfarm-parallel-observation.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);});
select('normal');
