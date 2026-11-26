import {validateJointReplay} from './joint-replay.js';
import {abstentionText} from './weighted-fusion.js';
import {scenarios,TOTAL_STEPS,buildEvent,createWeightedReport,explainEvent} from './demo-engine.js';
scenarios.recorded={title:'X-IIoTID 저장 모델 사례',traffic:Array(8).fill(0),fault:false};
let importedReplay=null;
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let events=[],timer=null,status='idle',step=0,currentReport=null,history=[],scenarioId='ddos',runId=crypto.randomUUID(),selectedDevice='gateway';
try{const saved=JSON.parse(localStorage.getItem('greenhouse-weighted-demo-reports')||'[]');if(Array.isArray(saved))history=saved.filter(x=>['weighted_demo','weighted_benchmark'].includes(x.report_kind)&&['mock','model'].includes(x.legacy_report?.mode)&&scenarios[x.legacy_report.scenario_id]&&Array.isArray(x.weighted_results)).slice(0,12);}catch{}
const limitationText={
'Industrial gateway benchmark, not a field smart farm':'산업용 게이트웨이 자료이며 스마트팜 현장 실측이 아닙니다.',
'Publisher row correlation inherited; imperfect timestamps and no attack-run IDs':'배포자의 행 결합을 사용합니다. 시각 오류와 공격 실행 회차 정보 부족이 남아 있습니다.',
'Dependent components cannot be divided to create rare-class test support':'독립 표본이 부족한 유형을 억지로 나눠 시험 표본을 만들지 않았습니다.',
'Representative window sampling changes flow/class proportions':'대표 시간창을 선택해 원본과 흐름·유형 비율이 달라집니다.',
'Train-only and excluded classes cannot be claimed as held-out supported':'학습 전용·제외 유형의 시험 성능을 주장하지 않습니다.',
'Four new models must be trained; old NF/Farm and old X runs are incompatible':'네 모델 모두 새 공통 분할로 학습해야 합니다. 기존 모델은 혼합하지 않습니다.',
'No sensor-fault ground truth or automatic response':'센서 고장 정답·고장 판별·자동 대응이 없습니다.',
'Selected examples; full evaluation metrics are in evaluation.json, not this example report':'선택된 사례입니다. 전체 성능은 별도 평가 파일에서 확인해야 합니다.'};
const names={Normal:'Normal · 공격 경보 없음',ddos:'DDoS · 공격 의심',scanning:'Scanning · 탐색 의심',RDOS:'RDOS · 호스트 공격 의심',Generic_scanning:'Generic scanning · 탐색 의심'};
const devices={temperature:['온도 센서 · SF-TEMP-01','온실 온도를 관측하는 가상 센서입니다. 현재 모델에는 센서 고장 정답이 없으며 고장을 실제 탐지하지 않습니다.'],humidity:['습도 센서 · SF-HUM-01','온실 습도 관측을 표현한 가상 장비입니다. 표시된 상태는 실제 센서에서 수집한 정보가 아닙니다.'],irrigation:['관수 제어기 · SF-WATER-01','농장 급수 제어를 표현합니다. 이 데모는 펌프 정지·밸브 변경 같은 제어 명령을 실행하지 않습니다.'],ventilation:['환기 제어기 · SF-FAN-01','환기 제어를 표현한 가상 장비입니다. 네트워크 경고만으로 작물 피해나 환기 장치 고장을 확정할 수 없습니다.'],switch:['스위치 · SF-SW-01','온실 장비의 통신을 모으는 가상 장비입니다. 연결선은 시나리오 설명을 위한 구성입니다.'],gateway:['게이트웨이 · SF-GW-01','온실과 관리 서버의 통신을 연결합니다. 경고 위치는 가상 장비 매핑이며 실제 감염 위치를 확정하지 않습니다.'],server:['관리 서버 · SF-SRV-01','농장 관리 서비스를 표현합니다. 공격 유형은 예시 모델의 출력이며 실제 서비스 장애를 확정하지 않습니다.']};
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const time=n=>'00:'+String(n).padStart(2,'0');
function toast(message){$('#toast').textContent=message;$('#toast').classList.add('visible');setTimeout(()=>$('#toast').classList.remove('visible'),3000);}
function stopTimer(){if(timer!==null)clearInterval(timer);timer=null;}
function selectDevice(id){selectedDevice=id;$$('.device').forEach(d=>d.classList.toggle('selected',d.dataset.device===id));const [title,desc]=devices[id];$('#device-detail').innerHTML=`<span class="detail-icon">ⓘ</span><div><strong>${title}</strong><p>${desc}</p></div>`;}
$('.crop-grid').innerHTML=Array.from({length:36},()=>'<span>♧</span>').join('');
function chart(){
 if(importedReplay&&events.some(e=>!Number.isFinite(e.packets))){$('#traffic-chart').innerHTML='<span class="chart-placeholder">원본 패킷 수가 없는 사례가 있어 차트를 표시하지 않습니다.</span>';return;}
 if(!events.length){$('#traffic-chart').innerHTML='<span class="chart-placeholder">시나리오를 재생하면 통신 변화가 표시됩니다.</span>';return;}
 const max=Math.max(50,...scenarios[scenarioId].traffic)*1.18;const points=events.map((e,i)=>[i/(TOTAL_STEPS-1)*500,105-e.packets/max*98]);
 const line=points.map(p=>p.join(',')).join(' ');const end=points.at(-1)[0];
 $('#traffic-chart').innerHTML=`<svg viewBox="0 0 500 115" preserveAspectRatio="none" role="img" aria-label="예시 패킷 ${events.map(e=>e.packets).join(', ')}"><defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8dad78" stop-opacity=".25"/><stop offset="1" stop-color="#8dad78" stop-opacity=".02"/></linearGradient></defs><polygon points="0,115 ${line} ${end},115" fill="url(#area)"/><polyline points="${line}" fill="none" stroke="#83a16f" stroke-width="2.5" vector-effect="non-scaling-stroke"/>${points.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="3" fill="#fff" stroke="#83a16f" stroke-width="2"/>`).join('')}</svg>`;
}
function setPrediction(prefix,p){
 const badge=$(`#${prefix}-status`),label=$(`#${prefix}-label`),bar=$(`#${prefix}-bar`);
 badge.className='result-badge';label.className='prediction-label';bar.className='';
 if(!p){badge.textContent='대기';label.textContent='아직 관측하지 않았어요';$(`#${prefix}-score`).textContent='—';bar.style.width='0';return;}
 if(p.status!=='ok'){badge.textContent=p.status==='unavailable'?'입력 없음':'처리 오류';label.textContent=p.status==='unavailable'?'판단할 관측이 없습니다':'정상으로 판단할 수 없습니다';$(`#${prefix}-score`).textContent='—';bar.style.width='0';return;}
 badge.textContent=p.attack_detected?'공격 의심':'경보 없음';badge.classList.add(p.attack_detected?'danger':'good');
 label.textContent=names[p.predicted_label]||p.predicted_label;label.classList.toggle('danger',p.attack_detected);bar.classList.toggle('danger',p.attack_detected);
 $(`#${prefix}-score`).textContent=(p.attack_score*100).toFixed(1)+'%';bar.style.width=(p.attack_score*100)+'%';
}
function policyOptions(){if(importedReplay)return {nidsWeight:importedReplay.policy.weights.nids,threshold:importedReplay.policy.threshold,linkage:'same_event'};return {nidsWeight:Number($('#nids-weight').value)/100,threshold:Number($('#fusion-threshold').value)/100,linkage:$('#linkage-select').value};}
function render(){
 const last=events.at(-1),attack=last?.weighted_result.attack_detected===true,fault=last?.assumedFault===true,observed=events.length>0;
 $('#observations').innerHTML=`${events.length} <small>건</small>`;$('#observation-caption').textContent=observed?(importedReplay?'배포 데이터에서 선택한 관측 사례':'재생 구간의 허구 관측 레코드'):'재생을 시작하면 기록이 나타납니다';
 $('.verification-panel .tag').textContent=importedReplay?'배포 데이터 사례':'허구 기록';
 $('#alert-count').innerHTML=`${events.filter(e=>e.weighted_result.attack_detected).length} <small>건</small>`;
 $('#alert-caption').textContent=attack?'공격 의심으로 분류한 예시 관측':'모델 예시 출력에 따른 경고';
 const incomplete=observed&&last.weighted_result.status==='abstained';
 for(const id of ['nids-weight','fusion-threshold','linkage-select'])$('#'+id).disabled=!!importedReplay||status==='running'||status==='paused';
 const options=policyOptions();$('#weight-value').textContent=`${Math.round(options.nidsWeight*100)}% / HIDS ${Math.round((1-options.nidsWeight)*100)}%`;$('#threshold-value').textContent=options.threshold.toFixed(2);
 $('#overall-status').textContent=attack?'공격 의심':incomplete?'확인 불충분':fault?'고장 가정 시연':observed?'공격 경보 없음':'재생 대기';
 $('#overall-status').style.color=attack?'#c46955':incomplete?'#748079':fault?'#b1883e':observed?'#68855a':'#475d47';
 $('#overall-caption').textContent=attack?'예시 탐지 · 고장 여부 미확인':incomplete?'누락/오류는 정상 판정이 아닙니다':fault?'시나리오 가정이며 모델 판정 아님':observed?'예시 결과 · 고장·건강 상태는 미확인':'실제 모델은 아직 연결되지 않았습니다';
 const live=$('#live-state');live.classList.toggle('running',status==='running');live.innerHTML=`<i></i> ${status==='running'?'재생 중':status==='paused'?'일시정지':status==='complete'?'재생 완료':'대기'}`;
 $('#play-button').innerHTML=status==='running'?'Ⅱ 일시정지':status==='paused'?'▶ 이어서 재생':status==='complete'?'↻ 다시 재생':'▶ 시나리오 재생';
 $('#scenario-select').disabled=status==='running'||status==='paused';$('#missing-host').disabled=!!importedReplay||$('#scenario-select').disabled;$('#host-error').disabled=!!importedReplay||$('#scenario-select').disabled;$('#report-button').disabled=!observed||(!!importedReplay&&status!=='complete');
 $('#progress').style.width=(events.length/TOTAL_STEPS*100)+'%';$('#replay-time').textContent=time(events.length*3)+' / 00:24';
 $('#replay-label').textContent=status==='running'?'관측 기록 재생 중':status==='paused'?'재생 일시정지':status==='complete'?'시나리오 재생 완료':'재생 준비 완료';
 $$('.device').forEach(d=>{d.classList.toggle('observed',observed&&['gateway','server'].includes(d.dataset.device));d.classList.toggle('alert',attack&&['gateway','server'].includes(d.dataset.device));d.classList.toggle('assumed-fault',fault&&d.dataset.device==='temperature');});
 $$('.link').forEach(l=>l.classList.toggle('flowing',status==='running'));['#gateway-link','#server-link','#external-link'].forEach(s=>$(s).classList.toggle('attacked',attack));
 $('#external-caption').textContent=attack?'공격 통신 가정 · 예시 경고':'가상 통신 경로';
 const preds=last?.result.branch_predictions||[];setPrediction('nids',preds.find(p=>p.modality==='nids'));setPrediction('hids',preds.find(p=>p.modality==='hids'));
 $('#fusion-box').classList.toggle('danger',attack);$('#fusion-box').classList.toggle('incomplete',incomplete&&!attack);
 const w=last?.weighted_result;
 $('.weighted-controls p').textContent=importedReplay?(importedReplay.technical_check_only?'실행 점검 정책 · 조작 잠금':'검증에서 선택한 정책 · 조작 잠금'):'시연용 가중치 · 실제 데이터 최적화 전';
 $('#prediction-mode').textContent=importedReplay?(importedReplay.technical_check_only?'점검':'MODEL'):'MOCK';
 $('#nids-model-note').textContent=importedReplay?'불러온 파일의 고정 모델 결과 · 출처/가중치 독립 인증은 아님':'현재 카드는 실제 모델이 아닌 허구 출력';
 $('#fusion-box > div > span').textContent=importedReplay?(importedReplay.technical_check_only?'실행 점검 · 본학습 아님':'검증 선택 정책 · 저장 결과'):'시연용 · 실제 결합 성능 미검증';
 $('#fusion-label').textContent=!w?'관측 결과를 기다리고 있어요':w.status==='abstained'?'결합 보류 · 개별 결과를 확인하세요':w.attack_detected?'가중 결합 · 공격 의심':'가중 결합 · 공격 경보 없음';
 $('#fusion-description').textContent=!w?'시연용 비중과 기준을 선택하고 재생하세요.':w.status==='abstained'?abstentionText[w.abstention_reason]:`가중 점수 ${w.combined_score.toFixed(3)} / 경고 기준 ${w.threshold.toFixed(2)} · 사고 확률이나 정확도가 아닙니다.`;
 $('#weighted-comparison').textContent=!w?'개별 판정과 OR 참고 결과를 함께 표시합니다.':`개별 판정 ${w.binary_disagreement===null?'비교 불가':w.binary_disagreement?'불일치':'일치'} · OR 참고: ${last.result.attack_detected===null?'판정 보류':last.result.attack_detected?'공격 의심':'경보 없음'} · NIDS ${Math.round(w.weights.nids*100)}% / HIDS ${Math.round(w.weights.hids*100)}%. 유형은 각각 보존하며 고장은 미확인입니다.`;
 $('#event-count').textContent=events.length+' EVENTS';
 if(!events.length)$('#event-list').innerHTML='<div class="empty-events"><span>◷</span>아직 기록이 없습니다.<small>시나리오를 재생해 보세요.</small></div>';
 else $('#event-list').innerHTML=[...events].reverse().map(e=>`<div class="event-item ${e.weighted_result.attack_detected?'alert':e.assumedFault?'fault':''}"><i></i><div>${e.weighted_result.status==='abstained'?'가중 결합 보류':e.weighted_result.attack_detected?'가중 결합 공격 의심 예시 경고':e.assumedFault?'온도 센서 고장 가정 표시':'통신 관측 · 공격 경보 없음'}<span>${Number.isFinite(e.packets)?e.packets.toLocaleString('ko-KR'):'미측정'} 패킷 예시 · ${e.result.branch_predictions[1].status==='ok'?'NIDS / HIDS':e.result.branch_predictions[1].status==='unavailable'?'NIDS / HIDS 입력 없음':'NIDS / HIDS 처리 오류'}</span></div><time>${time(e.seq*3)}</time></div>`).join('');
 const explanation=importedReplay&&last?{facts:[`출처 ${importedReplay.dataset_id} · 원본 행 ID ${last.result.event_id}`,'같은 배포 행의 network26 / host30을 각각 처리했습니다.'],estimates:last.result.branch_predictions.map(p=>`${p.modality.toUpperCase()}: ${p.predicted_label} 추정`),unknowns:['원본 로그의 시간 정합을 독립 재검증하지 않았습니다.','스마트팜 현장·고장·감염 위치를 확정하지 않습니다.',...(importedReplay.technical_check_only?['실행 점검용 소규모 모델입니다. 본학습 성능이 아닙니다.']:[])],checks:['개별 경고와 최종 결합 결과를 함께 확인합니다.','원본 로그를 대조하고 사람의 검토를 거칩니다.']}:explainEvent(last);for(const key of ['facts','estimates','unknowns','checks'])$(`#${key}-list`).innerHTML=explanation[key].map(t=>`<li>${escape(t)}</li>`).join('');
 $('#report-count').textContent=history.length;chart();
}
function next(){step++;events.push(importedReplay?structuredClone(importedReplay.events[step-1]):buildEvent(scenarioId,step,{missingHost:$('#missing-host').checked,hostError:$('#host-error').checked,weightedOptions:policyOptions(),runId}));if(events.at(-1).weighted_result.attack_detected===true&&events.at(-2)?.weighted_result.attack_detected!==true)toast('가중 결합에서 공격 의심 예시 경고가 발생했습니다.');if(step>=TOTAL_STEPS){stopTimer();status='complete';saveReport();}render();}
function startTimer(){stopTimer();timer=setInterval(next,1100/Number($('#speed').value));}
function togglePlay(){if(status==='running'){stopTimer();status='paused';render();return;}if(status==='complete')reset(false);status='running';if(!events.length)next();if(status==='running')startTimer();render();}
function reset(showToast=true){stopTimer();events=[];step=0;status='idle';currentReport=null;runId=importedReplay?.report.legacy_report.run_id||crypto.randomUUID();render();if(showToast)toast('재생 상태를 초기화했습니다. 보고서 이력은 유지됩니다.');}
function saveReport(){currentReport=importedReplay?structuredClone(importedReplay.report):createWeightedReport(events,scenarioId,runId);const index=history.findIndex(x=>x.legacy_report.run_id===runId);if(index>=0)history[index]=currentReport;else history.unshift(currentReport);history=history.slice(0,12);try{localStorage.setItem('greenhouse-weighted-demo-reports',JSON.stringify(history));}catch{toast('브라우저 저장 공간이 없어 이번 보고서는 내려받아 보관하세요.');}renderHistory();}
function reportHTML(bundle){const isActual=bundle.legacy_report.mode==='model';const isFixture=bundle.report_kind==='weighted_benchmark'&&!isActual;const r=bundle.legacy_report,w=bundle.weighted_results.at(-1),last=r.results.at(-1),attack=bundle.weighted_results.some(x=>x.attack_detected===true),incomplete=bundle.weighted_results.some(x=>x.status==='abstained');const nids=last?.branch_predictions.find(x=>x.modality==='nids'),hids=last?.branch_predictions.find(x=>x.modality==='hids');
 return `<div class="report-banner"><b>${isActual?'저장 모델 · 배포 데이터 사례 보고서':isFixture?'실행 점검 · 본학습 성능 아님':'DEMO · 예시 예측 보고서'}</b><br>산업용 게이트웨이 자료 · 고장 미지원 · 자동 대응 없음</div><div class="report-summary"><div><small>시나리오</small><b>${escape(scenarios[r.scenario_id].title)}</b></div><div><small>모델 예시 결과</small><b>${attack?'공격 의심':incomplete?'확인 불충분':'공격 경보 없음'}</b></div></div><div class="report-row"><span>생성 시각</span><b>${escape(new Date(r.generated_at).toLocaleString('ko-KR'))}</b></div><div class="report-row"><span>처리한 예시 관측</span><b>${r.processed_events}건 · 입력/처리 불가 ${r.failed_events}건</b></div><div class="report-row"><span>고장 판별</span><b>미지원 · null</b></div><div class="report-section"><h3>${isActual?'검증에서 선택한 가중 결합':'시연·실행 점검용 가중 결합'}</h3><p>NIDS ${(w.weights.nids*100).toFixed(0)}% / HIDS ${(w.weights.hids*100).toFixed(0)}% · 기준 ${w.threshold.toFixed(2)}<br>${w.status==='abstained'?escape(abstentionText[w.abstention_reason]):`마지막 가중 점수 ${w.combined_score.toFixed(3)}`}<br>개별 이진 판정 ${w.binary_disagreement===null?'비교 불가':w.binary_disagreement?'불일치':'일치'} · ${isActual?'모델·정책 고정 후 내보낸 결과입니다.':'실제 최종 정책의 성능을 입증하지 않습니다.'}<br>OR 참고 결과는 별도로 보존하며 결합 성능 지표는 산출하지 않습니다.</p></div><div class="report-section"><h3>각 IDS의 관측 결과</h3><p>NIDS: ${escape(nids?.predicted_label||'관측 없음')}<br>HIDS: ${escape(hids?.status==='error'?'처리 오류':hids?.status==='invalid_input'?'입력 오류':hids?.predicted_label||'입력 없음')}<br>${bundle.report_kind==='weighted_benchmark'?'두 IDS는 공통 X 라벨 순서를 사용하며 개별 유형 판정을 보존합니다.':'유형은 출처별로 보존합니다.'}</p></div><div class="report-section"><h3>관측 사실 · ${bundle.report_kind==='weighted_benchmark'?'배포 데이터 사례':'허구 기록'}</h3><p>${bundle.report_kind==='weighted_benchmark'?'X-IIoTID의 정상/공격 사례를 선택해 보여줍니다. 시간순 트래픽이나 탐지 지연이 아닙니다.':'고정된 허구 플로우·호스트 관측을 재생했습니다.'} 네트워크 관측과 연결한 가상 장비는 게이트웨이와 관리 서버입니다. 실제 감염 위치나 농장 피해를 확정하는 정보가 아닙니다.</p></div><div class="report-section"><h3>미확인 사항</h3><p>${(last?.branch_predictions||[]).filter(p=>p.status!=='ok').map(p=>`${escape(p.modality.toUpperCase())}: ${p.status==='unavailable'?'입력 없음':'처리 오류'} · 정상 판정 불가<br>`).join('')}고장·감염 장비·공격 원인은 확정하지 않습니다. ${bundle.report_kind==='weighted_benchmark'?'유형은 모델 추정입니다. 같은 배포 행의 두 관측이지만 원본 로그의 시간 정합을 독립 재검증한 것은 아닙니다.':'유형은 모델 추정이며 가상 조합입니다.'}</p></div><div class="report-section"><h3>담당자 추가 확인</h3><ul>${r.recommendations.map(x=>`<li>${escape(x.text)}</li>`).join('')}</ul><p><b>사람의 확인이 필요합니다. 자동 조치를 실행하지 않았습니다.</b></p></div><div class="report-section"><h3>해석 범위와 한계</h3><ul>${r.limitations.map(x=>`<li>${escape(limitationText[x]||x)}</li>`).join('')}</ul></div>`;
}
function openReport(r){currentReport=r;$('#report-dialog .eyebrow').textContent=r.legacy_report.mode==='model'?'SAVED MODEL REPORT':r.report_kind==='weighted_benchmark'?'TECHNICAL CHECK REPORT':'MOCK INCIDENT REPORT';$('#report-content').innerHTML=reportHTML(r);$('#report-dialog').showModal();}
function renderHistory(){const box=$('#report-history');if(!history.length){box.innerHTML='<div class="panel empty-events" style="height:240px"><span>▤</span>아직 생성된 보고서가 없습니다.<small>대시보드에서 시나리오를 재생해 보세요.</small></div>';return;}
 box.innerHTML=history.map((bundle,i)=>{const r=bundle.legacy_report;return `<article class="history-card"><div><h3>${escape(scenarios[r.scenario_id].title)} <span class="tag">${r.mode==='model'?'저장 모델':bundle.report_kind==='weighted_benchmark'?'실행 점검':'MOCK'}</span></h3><p>${escape(new Date(r.generated_at).toLocaleString('ko-KR'))} · 관측 ${r.processed_events}건 · 고장 미확인</p></div><button class="button secondary history-open" data-index="${i}">보고서 보기</button></article>`;}).join('');
 $$('.history-open').forEach(b=>b.addEventListener('click',()=>openReport(history[Number(b.dataset.index)])));
}
function view(name){$('#dashboard-view').hidden=name!=='dashboard';$('#reports-view').hidden=name!=='reports';$('#crumb').textContent=name==='reports'?'탐지 보고서':'관제 대시보드';$$('.nav-item[data-view]').forEach(b=>b.classList.toggle('active',b.dataset.view===name));if(name==='reports')renderHistory();window.scrollTo({top:0,behavior:'smooth'});}
$('#play-button').addEventListener('click',togglePlay);$('#reset-button').addEventListener('click',()=>reset());
$('#scenario-select').addEventListener('change',e=>{scenarioId=e.target.value;if(scenarioId!=='recorded'){importedReplay=null;$('#linkage-select').value='scenario_composition';$('#source-badge').textContent='DEMO · 허구 출력';$('#mode-notice').textContent='허구 데모입니다. 실제 모델 예측과 구분합니다.';$('#import-status').textContent='허구 데모 모드';}reset(false);if(scenarios[scenarioId].fault)toast('고장 상태는 시나리오 가정입니다. 실제 고장 모델은 미지원입니다.');});
$('#speed').addEventListener('change',()=>{if(status==='running')startTimer();});
for(const [id,other] of [['missing-host','host-error'],['host-error','missing-host']])$(`#${id}`).addEventListener('change',()=>{if($(`#${id}`).checked)$(`#${other}`).checked=false;reset(false);toast('관측 조건을 바꿨습니다. 새로 재생해 확인하세요.');});
for(const id of ['nids-weight','fusion-threshold','linkage-select'])$('#'+id).addEventListener('change',()=>reset(false));
$$('.device').forEach(b=>b.addEventListener('click',()=>selectDevice(b.dataset.device)));
$$('[data-view]').forEach(b=>b.addEventListener('click',()=>view(b.dataset.view)));
['#help','#guide-button','#connect-button'].forEach(s=>$(s).addEventListener('click',()=>$('#guide-dialog').showModal()));
$$('.close-modal').forEach(b=>b.addEventListener('click',()=>b.closest('dialog').close()));
$$('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}}));
$('#report-button').addEventListener('click',()=>{saveReport();openReport(currentReport);render();});
$('#download-report').addEventListener('click',()=>{if(!currentReport)return;const blob=new Blob([JSON.stringify(currentReport,null,2)],{type:'application/json'});const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='smartfarm-mock-report-'+currentReport.legacy_report.run_id.slice(0,8)+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);});
$('#print-report').addEventListener('click',()=>window.print());
window.addEventListener('beforeunload',stopTimer);renderHistory();render();selectDevice(selectedDevice);


function acceptReplay(value){
 const r=validateJointReplay(value);stopTimer();importedReplay=r;
 if(!$('#scenario-select option[value="recorded"]'))$('#scenario-select').add(new Option('X-IIoTID 저장 모델 사례','recorded'));
 $('#scenario-select').value='recorded';scenarioId='recorded';$('#missing-host').checked=false;$('#host-error').checked=false;
 scenarios.recorded.traffic=r.events.map(e=>e.packets??0);
 if(!$('#linkage-select option[value="same_event"]'))$('#linkage-select').add(new Option('같은 배포 행의 두 관측','same_event'));$('#linkage-select').value='same_event';$('#nids-weight').value=r.policy.weights.nids*100;$('#fusion-threshold').value=r.policy.threshold*100;
 $('#source-badge').textContent=r.technical_check_only?'실행 점검 · 본학습 아님':'저장 모델 · 배포 데이터';
 $('#mode-notice').textContent=r.technical_check_only?'소규모 모델의 실행 점검 결과입니다. 실제 최종 성능·가중치 검증 결과가 아닙니다.':'고정된 네 모델과 정책의 저장 결과입니다. 배포자가 결합한 산업용 데이터 사례이며 스마트팜 현장 실측이 아닙니다.';
 $('#import-status').textContent=`${r.dataset_id} · 8개 선택 사례 · 비중/기준 고정 · 파일 일관성 검사 통과`;
 reset(false);toast('결과 파일을 불러왔습니다. 재생을 시작하세요.');
}
$('#replay-file').addEventListener('change',async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>20*1024*1024)throw Error('20MB 이하 결과 파일을 사용하세요.');acceptReplay(JSON.parse(await f.text()));}catch(error){toast(error.message);}finally{e.target.value='';}});
async function fetchReplay(url){try{const r=await fetch(url);if(!r.ok)throw Error('연결할 재생 API가 없습니다. 결과 JSON을 불러오거나 로컬 재생 서버를 실행하세요.');acceptReplay(await r.json());}catch(error){toast(error.message);}}
$('#load-local-replay').addEventListener('click',()=>fetchReplay('/api/replay'));
$('#load-readiness-replay').addEventListener('click',()=>fetchReplay('joint-readiness-replay.json'));
