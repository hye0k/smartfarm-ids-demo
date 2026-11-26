import {validateOutputResult,illustrativeResult} from './output-result.js';
const $=s=>document.querySelector(s);let current=null;
const labels={attack_suspected:'공격 의심',no_attack_alarm:'공격 경보 없음',insufficient_evidence:'판단 보류'};
$('.crop-grid').innerHTML=Array.from({length:36},()=>'<span>♧</span>').join('');
function render(){
 const row=current?.final_results[Number($('#case-select').value)||0];if(!row)return;
 $('#final-label').textContent=labels[row.final_label];$('#verdict').classList.toggle('danger',row.attack_detected===true);
 $('#final-score').textContent=row.combined_score===null?'입력 없음·오류로 가중 판단을 보류합니다.':`최종 점수 ${row.combined_score.toFixed(3)} / 경고 기준 ${row.threshold.toFixed(2)}`;
 $('#final-policy').textContent=`NIDS ${(row.weights.nids*100).toFixed(0)}% · HIDS ${(row.weights.hids*100).toFixed(0)}% · ${current.demo_only?'허구 예시 비중이며 실제 선택 정책이 아닙니다.':'검증에서 고정해 내보낸 정책입니다. 파일의 출처를 독립 인증한 것은 아닙니다.'}`;
 for(const branch of ['nids','hids']){const p=row.evidence[branch];$('#'+branch+'-evidence').textContent=p.status==='ok'?`공격 점수 ${p.attack_score.toFixed(3)} · 유형 ${p.attack_type||'미제공'} · 관측 ${p.observation_id}`:`상태 ${p.status} · 정상 판정으로 대체하지 않습니다.`;}
 document.querySelectorAll('.device').forEach(d=>d.classList.toggle('alert',row.attack_detected===true&&['gateway','server'].includes(d.dataset.device)));
 $('#live-state').textContent='저장된 선택 사례';$('#external-caption').textContent='가상 통신 경로 · 실제 감염 위치 미확정';
}
function accept(result){
 validateOutputResult(result);current=result;const select=$('#case-select');select.replaceChildren();
 result.final_results.forEach((r,i)=>{const o=document.createElement('option');o.value=String(i);o.textContent=r.event_id;select.append(o);});select.disabled=false;
 $('#source-status').textContent=result.demo_only?'허구 예시 · 실험 아님':'저장된 모델 평가 결과';
 $('#file-status').textContent=result.demo_only?'동일한 두 IDS 점수도 비중에 따라 최종 판정이 달라질 수 있음을 보여주는 허구 예시입니다. 모델 성능이나 실제 최적 가중치가 아닙니다.':`${result.evaluation_id} · ${result.final_results.length}개 사례 · 형식/가중 점수 일관성 확인. 실제 출처·모델 품질을 독립 검증하는 기능은 아닙니다.`;
 render();
}
$('#case-select').addEventListener('change',render);$('#demo-button').addEventListener('click',()=>accept(illustrativeResult()));$('#print-button').addEventListener('click',()=>window.print());
$('#result-file').addEventListener('change',async event=>{const file=event.target.files[0];if(!file)return;try{if(file.size>30*1024*1024)throw new Error('파일은 30MB 이하여야 합니다.');accept(JSON.parse(await file.text()));}catch(error){$('#file-status').textContent='불러오기 실패: '+error.message;}event.target.value='';});
$('#api-button').addEventListener('click',async()=>{try{const response=await fetch('/api/result');if(!response.ok)throw new Error('로컬 결과 API가 없습니다. JSON 파일을 직접 불러오세요.');accept(await response.json());}catch(error){$('#file-status').textContent=error.message;}});
document.querySelectorAll('.device').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('.device').forEach(d=>d.classList.remove('selected'));button.classList.add('selected');$('#device-detail strong').textContent=button.querySelector('strong').textContent;$('#device-detail p').textContent='스마트팜 적용을 가정한 가상 자산입니다. 최종 경고의 표시만으로 실제 감염 장비·고장 원인을 확정할 수 없습니다.';}));
