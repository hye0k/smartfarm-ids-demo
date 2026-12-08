// Time selection is presentation-only; timestamps never enter the frozen model.
import {hidsText} from './hids-runtime.js?v=hids-final-v2';
export function kstInputToISO(value){
 if(!value)return null;
 if(!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?$/.test(value))throw Error('시작·종료 시각을 확인하세요.');
 const iso=value+'+09:00',ms=Date.parse(iso);
 if(!Number.isFinite(ms)||new Date(ms+9*3600000).toISOString().slice(0,value.length)!==value)throw Error('존재하는 날짜·시각을 선택하세요.');
 return iso;
}
export function filterObservationTime(results,{start=null,end=null}={}){
 const from=start==null?-Infinity:Date.parse(start),to=end==null?Infinity:Date.parse(end);
 if(Number.isNaN(from)||Number.isNaN(to)||from>to)throw Error('시작 시각은 종료 시각보다 늦을 수 없습니다.');
 return results.filter(r=>{const t=Date.parse(r.observation.observed_at);return Number.isFinite(t)&&t>=from&&t<=to;});
}
export function observationTimeLabel(o){
 if(o.source?.kind==='authored_synthetic')return '가상 데모 시각';
 return o.synthetic===true?'시연용 부여 시각':o.time_source==='pcap_first_seen_ms'?'PCAP 재추출 시각 · 현장 시계 검증 별도':'파일 제공 시각 · 출처 확인 별도';
}
export function channelLogs(results,channel){
 if(!['hids','equipment'].includes(channel))throw Error('지원하지 않는 로그 종류');
 return results.filter(r=>r.observation[channel]!=null).sort((a,b)=>Date.parse(a.observation.observed_at)-Date.parse(b.observation.observed_at)).map(r=>({observation_id:r.observation.observation_id,device_id:r.observation.device_id,observed_at:r.observation.observed_at,time_source:observationTimeLabel(r.observation),synthetic:r.observation.synthetic===true,payload:r.observation[channel],inference:r[channel+'_result'],inference_state:r[channel+'_result']?.status??'model_not_connected'}));
}
export function channelLogSections(results){
 return [['hids','호스트 HIDS 입력 로그'],['equipment','설비 상태 입력 로그']].map(([key,title])=>{
  const logs=channelLogs(results,key);
  return {title,paragraphs:logs.length?logs.map(r=>`${r.observed_at} | ${r.device_id} | ${r.observation_id} | ${r.time_source} | ${r.inference?hidsText(r.inference):'모델 미연결·미분석'} | 입력: ${JSON.stringify(r.payload).length>2000?JSON.stringify(r.payload).slice(0,2000)+'… (보고서에서 축약, 전체는 JSON 저장)':JSON.stringify(r.payload)}`):['선택한 시간대에 제공된 기록이 없습니다. 정상 판정이 아닙니다.']};
 });
}
