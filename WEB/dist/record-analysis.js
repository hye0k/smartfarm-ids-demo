import {channelLogSections} from './record-logs.js?v=fictional-demo-v1';
import {hidsSummary} from './hids-runtime.js?v=hids-final-v2';
import {FLOW_FIELDS, validateObservation} from './single-observation.js';
import {parseCSV} from './nids-runtime.js';

export const MAX_RECORDS=100;
export function parseRecordFile(text,name){
 if(new TextEncoder().encode(text).length>2*1024*1024)throw Error('2MB 이하 파일을 사용하세요.');
 let values;
 if(name.toLowerCase().endsWith('.csv')){
  values=parseCSV(text,MAX_RECORDS).map(row=>({input_contract:'single-observation-v1',observation_id:row.observation_id,device_id:row.device_id,observed_at:row.observed_at,profile:row.profile,synthetic:row.synthetic==='true',nids:Object.fromEntries(FLOW_FIELDS.map(([key])=>[key,row[key]??''])),hids:null}));
 }else if(name.toLowerCase().endsWith('.json')){
  let data;try{data=JSON.parse(text.replace(/^\uFEFF/,''));}catch{throw Error('JSON 문법을 확인하세요.');}
  values=Array.isArray(data)?data:data?.input_contract==='observation-batch-v1'?data.observations:[data];
 }else throw Error('JSON 또는 지정된 열을 가진 CSV 파일을 선택하세요. 원시 로그·PCAP·ZIP은 지원하지 않습니다.');
 if(!Array.isArray(values)||!values.length||values.length>MAX_RECORDS)throw Error(`파일 하나에 1~${MAX_RECORDS}건을 넣으세요.`);
 const seen=new Set();
 return values.map((value,i)=>{
  try{
   if(!value||Array.isArray(value)||typeof value!=='object')throw Error('관측 객체가 필요합니다.');
   const o=structuredClone(value);
   if(o.equipment!=null&&(typeof o.equipment!=='object'||Array.isArray(o.equipment)))throw Error('설비 기록은 객체여야 합니다.');
   // Equipment data is retained for inspection only, never passed to the NIDS model.
   validateObservation({...o,hids:o.hids??(o.equipment?{}:null)});
   const key=JSON.stringify([o.device_id,o.observation_id]);
   if(seen.has(key))throw Error('같은 장치·관측 ID가 중복됐습니다.');
   seen.add(key);return o;
  }catch(e){throw Error(`${i+1}번째 기록: ${e.message}`);}
 });
}
export function recordState(result){
 const r=result.records[0];return r.status!=='ok'?'held':r.attack_score>=result.threshold?'alert':'clear';
}
export function summarizeRecords(results){
 const sorted=[...results].sort((a,b)=>Date.parse(a.observation.observed_at)-Date.parse(b.observation.observed_at));
 return {count:results.length,alerts:results.filter(r=>recordState(r)==='alert').length,clear:results.filter(r=>recordState(r)==='clear').length,held:results.filter(r=>recordState(r)==='held').length,devices:new Set(results.map(r=>r.observation.device_id)).size,first:sorted[0]?.observation.observed_at??null,last:sorted.at(-1)?.observation.observed_at??null,synthetic:results.filter(r=>r.observation.synthetic===true).length};
}
export function analysisReportSections(results,filename,timeRange={}){
 const s=summarizeRecords(results);
 const e1=hidsSummary(results,'hids'),e2=hidsSummary(results,'equipment');
 const fictional=results.length>0&&results.every(r=>r.observation.source?.kind==='authored_synthetic');
 return [
  {title:'분석 요약',paragraphs:[`파일: ${filename} / 총 ${s.count}건 / 표시 장치 ${s.devices}개.`,`NIDS 공격 의심 ${s.alerts}건 / 경보 없음 ${s.clear}건 / 미실행·판정 보류 ${s.held}건 (네트워크 입력 없는 기록 포함).`,`E1 호스트: 입력 ${e1.provided}건 / 분석 ${e1.scored}건 / 공격 의심 ${e1.alerts}건 / 입력 중 보류 ${e1.held}건.`,`E2 설비: 입력 ${e2.provided}건 / 분석 ${e2.scored}건 / 공격 의심 ${e2.alerts}건 / 입력 중 보류 ${e2.held}건.`,`관측 범위: ${s.first??'없음'} ~ ${s.last??'없음'}. 연속 수집이나 이상 지속시간이 확인됐다는 뜻은 아닙니다.`]},
  {title:'선택한 관측 시간',paragraphs:[results.every(r=>r.observation.source?.kind==='authored_synthetic')?'현재 파일의 장치·시각·수치는 모두 가상입니다. 실제 동시 수집 사건이나 공격의 인과관계를 나타내지 않습니다.':'세 채널 묶음 예시는 서로 다른 출처의 개별 기록입니다. NIDS의 PCAP 시각과 E1·E2의 표시용 시각을 같은 사건의 시간축으로 연결하지 않습니다.',`시작 ${timeRange.start??'제한 없음'} / 종료 ${timeRange.end??'제한 없음'}. 시작·종료를 포함한 관측 시각 기준이며, 수신 시각이나 모델의 지속시간이 아닙니다.`,...(fictional?[]:[`원본 NF에는 절대 시각이 없습니다. Farm100은 PCAP 재추출 시각을 사용합니다. 가상 예제에 부여한 시각과 구분합니다.`])]},
  {title:'원본 출처와 참조 라벨',paragraphs:fictional?['기기·시각·측정값을 작성한 가상 데모 로그입니다. 세 상태를 보여주려고 고정 모델의 판정을 확인하여 입력을 선택했습니다. 실제 측정 자료·공격 정답·성능 평가 표본이 아닙니다.','상황 설명은 작성자의 가정으로, 모델 입력에 사용하지 않습니다. 모델 점수와 판정은 실제 계산 결과이며 가정과 다를 수 있습니다.','장치 ID는 구성도 표시용입니다. 이 시연으로 정확도·공격 인과관계·현장 효과를 입증하지 않습니다.']:[...(results.some(r=>r.observation.source?.kind==='authored_synthetic')?['가상 데모 로그: 실제 측정·공격 정답 자료가 아닙니다. 상황 설명은 작성자의 가정이고 모델 점수·판정에 사용하지 않습니다.']:[]),`파일에 Farm-Flow 재추출 출처를 기재한 기록 ${results.filter(r=>r.observation.source?.dataset==='Farm-Flow NFStream re-extraction').length}건. 기본 Farm100은 고정 난수로 선별했으며 예측을 보고 행을 고르지 않았습니다.`,`장치 ID SF-GW-01은 구성도 표시용 매핑일 수 있으며 실제 장치 신원 확인이 아닙니다. 참조 라벨은 캡처 시나리오 기준입니다. 선택 자료의 참조 정상 ${results.filter(r=>r.observation.reference_label?.binary===0).length}건·공격 ${results.filter(r=>r.observation.reference_label?.binary===1).length}건입니다. 100건 재생으로 독립 성능이나 오탐률을 주장하지 않습니다.`]},
  {title:'현재 분석 범위',paragraphs:['현재 NIDS는 NF 사전 학습 A에 Farm300개 트리를 추가 학습한43차 모델입니다. 이진 기준은 검증에서 고정한0.819064입니다. 공격 유형은 원본 A의 참고 추정이며 Farm 또는 새 이진 관문에서 유형 성능을 검증한 것은 아닙니다. B는 연구 기록입니다.',results.some(r=>r.hids_result||r.equipment_result)?'E1 LightGBM과 E2 HYBRID-PR을 실행합니다. E1은 프로세스12개, E2는 설비14개와 과거 변화·정상 관계식을 사용합니다. E2는 첫30관측 보류, 관계식은 과거900관측 전 학습 중심값·이후 최대3600관측 중앙값을 사용합니다. 입력 부족은 보류하며 자동 수집은 연결 전입니다.':'호스트 HIDS와 설비 모델은 아직 연결되지 않았습니다. 해당 기록이 있어도 미분석으로 표시하며 정상으로 대체하지 않습니다. 자동 로그 수집은 연결 전입니다.',`가상으로 표시된 기록 ${s.synthetic}건. 다른 기록도 수집 출처와 장치 신원이 검증됐다는 뜻은 아닙니다. target·파일명·장치 ID는 탐지 입력에서 제외합니다.`]},
  {title:'관측별 결과',paragraphs:[...results].sort((a,b)=>Date.parse(a.observation.observed_at)-Date.parse(b.observation.observed_at)).map(r=>{const row=r.records[0],state=recordState(r);return `${r.observation.observed_at} | ${r.observation.device_id} | ${r.observation.observation_id} | ${state==='alert'?'공격 의심':state==='clear'?'경보 없음':'미실행·보류'} | 점수 ${row.attack_score?.toFixed(6)??'없음'} | 추정 유형 ${row.attack_type??'없음'} | 참조 시나리오 ${r.observation.reference_label?.scenario??r.observation.target?.attack_fine??'미제공'}${row.reason?' | '+row.reason:''}`;})},
  ...channelLogSections(results),
  ...(results.some(r=>r.hids_result||r.equipment_result)?[{title:'연결한 HIDS의 평가 범위와 한계',paragraphs:[
   'E1 LightGBM: 시험13412건, 정확도74.92%, 정밀도99.62%, 공격 재현율64.19%. CMD 그룹을 분리했지만 시험 입력의95.44%는 학습에도 같은 피처 조합이 존재합니다. 새로운 장치·환경의 성능으로 일반화하지 않습니다.',
   'E2 HYBRID-PR: 같은 시험34500건의 사후 탐색 재생에서 정확도94.15%, 정밀도97.62%, 공격 재현율52.08%. 기존 E2 변화 경보 또는 정상 관계 경보를 사용합니다. 시험을 본 뒤 설계하여 새 독립 검증 결과가 아니며 고장과 공격을 구분하지 못합니다.',
   'E2는 원본 시각에 두 번의 불연속이 있어 파일 순서와 과거 관측 개수로 계산했습니다. 정상/공격 이진 라벨만 사용하며 고장 원인·공격 유형은 구분하지 않습니다.',
   '향후 별도 장치·수집 회차에서 평가하고, 정상 운전 범위와 공격 구간의 차이를 확인해야 합니다. 동시 수집 자료 확보 전에는 세 채널의 인과관계나 결합 효과를 주장하지 않습니다.'
  ]}]:[]),
  {title:'점검 안내',paragraphs:['공격 의심 기록은 해당 시각의 접속·서비스·원본 통신을 정상 작업 기록과 대조하세요. 유형은 통신 수치 기반 추정으로 실제 공격 내용이나 장치 감염의 확인이 아닙니다.','미실행·보류 기록은 필수 피처·단위·지원 범위를 확인하세요. 경보 없음은 안전 확정이 아닙니다. 관측하지 않은 로그인·설정 변경·설비 고장을 추정해 채우지 않습니다.']},
  {title:'해석의 한계',paragraphs:['점수는 실제 사고 확률이 아닙니다. 한 파일의 경보 건수는 탐지 정확도나 오탐률이 아닙니다. 연속 점을 선으로 연결하거나 빈 시간대를 정상으로 간주하지 않습니다.','호스트·설비·네트워크 기록의 인과관계나 공격 원인 판별은 검증하지 않았습니다. 장치 ID는 입력 메타데이터이며 구성도는 점검 위치를 찾기 위한 보조 정보입니다.','파일은 브라우저에서 처리합니다. 결과는 현재 탭에만 남으므로 새로고침 전 JSON 또는 PDF로 저장하세요.']}
 ];
}
