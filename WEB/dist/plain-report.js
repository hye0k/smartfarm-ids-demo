import {hidsText} from './hids-runtime.js?v=hids-final-v2';
import {DEVICES} from './devices.js';
import {renderReportDocument} from './report-layout.js';
const types={Normal:'정상으로 가정',ddos:'DDoS · 분산 서비스 거부',dos:'DoS · 서비스 거부',scanning:'Scanning · 서비스 탐색',password:'Password · 인증 시도 공격',backdoor:'Backdoor · 비인가 원격 접근',injection:'Injection · 입력값 악용',xss:'XSS · 악성 스크립트',mitm:'MITM · 중간 경로 개입',ransomware:'Ransomware · 랜섬웨어 관련 통신'};
const definitions={ddos:'여러 출발지의 통신으로 서비스를 방해하는 공격 범주입니다. 이 플로우 하나로 여러 출발지의 존재를 확인한 것은 아닙니다.',dos:'서비스 이용을 방해하는 공격 범주입니다. 실제 서비스가 중단됐는지는 운영 기록으로 확인해야 합니다.',scanning:'접속 가능한 서비스나 대상을 탐색하는 공격 범주입니다. 현재 입력에는 IP·포트 목록이 없어 탐색 전체를 재구성하지 못합니다.',password:'계정 인증을 반복 시도하는 공격 범주입니다. 비밀번호 내용이나 로그인 성공 여부는 이 입력으로 확인하지 못합니다.',backdoor:'허가되지 않은 원격 접근과 관련된 공격 범주입니다. 실제 악성 프로그램 실행을 확인한 결과는 아닙니다.',injection:'비정상 입력으로 서비스 동작을 바꾸려는 공격 범주입니다. 모델은 통신 수치를 분석하며 실제 명령·SQL 내용은 읽지 않습니다.',xss:'웹 화면에 악성 스크립트를 넣는 공격 범주입니다. 현재 모델에는 스크립트 내용이 입력되지 않습니다.',mitm:'통신 중간에 개입하는 공격 범주입니다. 실제 내용 변조나 통신 무결성을 검증한 결과는 아닙니다.',ransomware:'랜섬웨어와 관련해 라벨이 붙은 통신 범주입니다. 파일 암호화나 감염 사실을 확인한 것은 아닙니다.'};
const displayType=v=>types[v]??String(v??'유형 미제공');
const number=v=>v===undefined||v===null||v===''?'미제공':Number.isFinite(Number(v))?Number(v).toLocaleString('ko-KR',{maximumFractionDigits:3}):'유효한 숫자 아님';
export function liveReportSections(result){
 const obs=result.observation??{},row=result.records?.[0];if(!row)throw Error('분석 결과가 없습니다.');
 const device=DEVICES[result.display_binding?.device_id]?.name??obs.device_id??'장치 미지정';
 const ok=row.status==='ok'&&Number.isFinite(row.attack_score),alarm=ok&&row.attack_score>=result.threshold;
 const verdict=!ok?'판정 보류':alarm?'공격 의심 경보':'공격 경보 없음';const sections=[];
 const add=(title,paragraphs,tone='neutral',technical=false)=>sections.push({title,paragraphs,tone,technical});
 add('핵심 요약',[`${device}에 연결된 네트워크 관측 1건을 분석한 결과: ${verdict}.`,!ok?(row.status==='unavailable'?'네트워크 관측이 없어 NIDS를 실행하지 않았습니다. 호스트·설비 결과는 각각의 분석 항목에서 확인하세요.':'입력에 문제가 있어 정상·공격을 판정하지 않았습니다. 누락·형식·범위를 확인한 뒤 다시 분석하세요.'):alarm?`공격과 관련된 통신 패턴으로 분류됐습니다. 추정 유형은 ${displayType(row.attack_type)}입니다. 실제 공격 내용이나 장비 감염이 확인됐다는 뜻은 아닙니다.`:'이 관측에서는 모델의 경보 기준을 넘지 않았습니다. 장치가 안전하거나 공격이 없다는 확정 판정은 아닙니다.'],alarm?'alert':ok?'clear':'warning');
 add('어느 관측을 확인했나',[`장치: ${device} (${obs.device_id??'미제공'}) / 관측 시간: ${obs.observed_at??'미제공'}`,`관측 ID: ${obs.observation_id??row.row_id} / 파일: ${result.filename??'파일명 미제공'}`]);
 if(obs.source?.dataset&&obs.source?.kind!=='authored_synthetic'&&obs.time_source!=='illustrative_index_not_source_time')add('데이터 출처와 시각',[`파일 기재 출처: ${obs.source.dataset} / 캡처: ${obs.source.capture_id??'미제공'} / 원본 행: ${obs.source.row_id??'미제공'}.`,`플로우 시작: ${obs.observed_at} / 종료: ${obs.source.flow_end_at??'미제공'}. PCAP 재추출 기록 시각이며 현장 시계 정확도를 별도 검증한 것은 아닙니다.`,obs.display_binding_note??'장치 ID의 실제 신원은 별도 확인해야 합니다.',`참고 시나리오 라벨: ${obs.reference_label?.scenario??'미제공'}. 캡처 시나리오 기준이며 개별 플로우의 악성 여부가 확인됐다는 뜻은 아닙니다.`]);
 if(obs.source?.kind==='authored_synthetic')add('가상 데모 로그',['기기·시각·측정값을 작성자가 가정한 시연 자료입니다. 실제 장치에서 수집한 기록이 아닙니다.',`상황 설명: ${obs.scenario_note??'가상 관측'}. 이 설명은 모델 입력이나 실측 정답이 아닙니다. 점수는 실제 모델이 계산하며 시연 가정과 다를 수 있습니다.`]);
 if(obs.time_source==='illustrative_index_not_source_time')add('실제 측정값과 시연 메타데이터',[`원본: ${obs.source?.dataset} / 행 ${obs.source?.row_id}. 값은 원본 측정값입니다.`,`표시 시각과 장치ID는 시연용입니다. 원본 시각: ${obs.source?.original_timestamp??'미제공'}. 이 시각으로 다른 IDS 경보와 같은 사건이라고 연결하지 않습니다.`]);
 add('관측 전달과 모니터링',[`전달 방식: ${result.delivery_mode==='manual'?'수동 파일 전달':'미제공'} / 수신 시간: ${result.received_at??'미제공'}.`,'현재 웹은 모니터링 프로그램 시제품입니다. 자동 로그 수집은 연결 전이며, 이후 수집기가 같은 관측 형식으로 전달하도록 설계합니다.']);
 const target=obs.target,hasTarget=target&&typeof target==='object'&&!Array.isArray(target);
 if(hasTarget){const expectedBinary=target.target_binary,actualBinary=ok?Number(alarm):null;const mismatch=ok&&((expectedBinary===0||expectedBinary===1)&&expectedBinary!==actualBinary||alarm&&target.attack_fine&&target.attack_fine!==row.attack_type);
  add('파일의 target과 실제 예측 비교',[
   `파일에 적힌 target: ${displayType(target.attack_fine)} / 모델 결과: ${verdict}${alarm?' · '+displayType(row.attack_type):''}.`,
   obs.synthetic===true||target.label_scope==='synthetic_scenario_assumption'?'이 파일은 가상으로 작성한 숫자 예제입니다. target은 작성자가 가정한 시나리오이며 실제 수집으로 검증된 정답이 아닙니다. target과 파일명은 모델 입력에 사용하지 않습니다.':'파일의 target은 참고 라벨입니다. 이 시스템이 해당 라벨의 정확성을 별도로 확인한 것은 아닙니다.',
   mismatch?'파일에 적힌 시나리오와 모델 결과가 다릅니다. 결과를 target에 맞춰 바꾸지 않았습니다. 실제 탐지 성능을 판단하려면 출처와 정답이 확인된 자료로 별도 평가해야 합니다.':'target과 예측이 같더라도 이 한 건만으로 실제 탐지 성능을 입증하지는 못합니다.'
  ],mismatch?'warning':'neutral');
 }
 add('네트워크 분석 · NIDS',ok?[
  `공격 점수 ${row.attack_score.toFixed(6)} / 경보 기준 ${result.threshold.toFixed(6)}. 점수가 기준 ${alarm?'이상이므로 경보를 표시':'미만이므로 경보를 표시하지 않음'}했습니다.`.replace('표시하지 않음했습니다','표시하지 않았습니다'),
  '이 점수는 모델의 분류 점수이며 실제 공격이 발생했을 확률로 해석하지 않습니다.',
  alarm?(definitions[row.attack_type]??'공격 유형의 추정 결과입니다. 실제 공격 내용을 확인하려면 추가 기록이 필요합니다.'):'공격 경보가 없으므로 2단계 공격 유형 분류는 실행하지 않았습니다.'
 ]:[`입력 처리 상태: ${row.status}. ${row.reason??'분석에 필요한 유효한 값을 확보하지 못했습니다.'}`]);
 add('호스트 내부 분석 · HIDS',result.hids_result?[hidsText(result.hids_result), '독립 연구 모델: '+result.hids_result.model+' / 기준 '+result.hids_result.threshold, '프로세스 지표 기반 이진 분류이며 공격 유형·로그인 성공·감염 원인은 판별하지 않습니다.']:[obs.hids?'호스트 입력은 있으나 현재 HIDS 실행 모델이 연결되지 않아 내부 상태를 분석하지 않았습니다.':'이번 파일에는 CPU·프로세스 등 호스트 내부 관측이 없어 HIDS를 실행하지 않았습니다.','미실행은 정상 판정이 아닙니다. 네트워크 결과만으로 장치 내부의 악성 프로그램 실행 여부를 판단하지 못합니다.']);
 add('설비 상태 분석',result.equipment_result?[hidsText(result.equipment_result), '독립 연구 모델: '+result.equipment_result.model+' / 기준 '+result.equipment_result.threshold, '고정 시험 정확도88.89%, 공격 재현율7.21%. 정상 비중이 커 정확도만으로 성능을 판단하지 않습니다. 고장·공격 원인 구분은 검증하지 않았습니다.']:[obs.equipment?'설비 기록은 있으나 설비 상태 모델이 연결되지 않아 분석하지 않았습니다.':'이번 관측에는 수위·펌프 등 설비 상태 기록이 없습니다.','미관측·미실행은 설비 정상 판정이 아닙니다. 호스트 보안과 설비 상태는 각각 분석합니다.']);
 const x=obs.nids??{},protocol={6:'TCP',17:'UDP',1:'ICMP',2:'IGMP',58:'ICMPv6'}[Number(x.PROTOCOL)]??'기타';
 if(obs.nids)add('실제로 확인한 통신 수치',[
  `통신 종류: ${protocol} (프로토콜 번호 ${number(x.PROTOCOL)}). 정방향: ${number(x.IN_BYTES)}바이트·${number(x.IN_PKTS)}패킷·${number(x.DURATION_IN)}ms.`,
  `역방향: ${number(x.OUT_BYTES)}바이트·${number(x.OUT_PKTS)}패킷·${number(x.DURATION_OUT)}ms. 최대 IP 패킷 길이: ${number(x.MAX_IP_PKT_LEN)}바이트.`,
  `TCP 플래그 정수값: 전체 ${number(x.TCP_FLAGS)}, 클라이언트 ${number(x.CLIENT_TCP_FLAGS)}, 서버 ${number(x.SERVER_TCP_FLAGS)}. 최대 TCP 윈도: 정방향 ${number(x.TCP_WIN_MAX_IN)}바이트, 역방향 ${number(x.TCP_WIN_MAX_OUT)}바이트.`,
  '위 수치는 실제 입력값의 요약입니다. 특정 수치가 경보의 원인이라고 확인한 설명 분석 결과는 아닙니다.'
 ]);
 add('관리자가 추가로 확인할 사항',!ok?['파일의 필수 수치와 단위를 확인하세요. 없는 값을 임의의 0으로 채우지 말고 원본 관측에서 확보한 뒤 재분석하세요.']:[
  '관측 시간대의 정상 작업 기록(업데이트·백업·자료 전송)과 접속 기록을 대조하세요.',
  alarm&&['injection','xss','password'].includes(row.attack_type)?'관리 서버의 웹 서비스·인증·오류 로그에서 실제 요청 내용과 로그인 성공 여부를 담당자가 확인해야 합니다.':alarm?'네트워크 관리자에게 관련 시간대의 원본 통신과 장치 접속·서비스 상태 기록 확인을 요청하세요.':'서비스 지연이나 접속 이상이 계속되면 경보가 없더라도 네트워크·호스트 원본 기록을 함께 확인하세요.',
  '이 안내는 추가 점검 항목입니다. 시스템은 장치를 자동 차단하거나 농장 설비를 제어하지 않습니다.'
 ]);
 if(result.equipment_result?.components)add('설비 HYBRID-PR 실행 근거',[
  '기존 LightGBM 또는 정상 관계식 경보를 사용하는 탐색 시제품입니다. 표시 점수는 두 하위 기준 대비 최대비율을 0~1로 바꾼 값이며 기준0.5는 확률50%가 아닙니다.',
  '경보 근거: '+(result.equipment_result.alarm_sources?.join(' + ')||'하위 기준 미만 또는 문맥 부족'),
  result.equipment_result.context_note??'첫30관측은 보류하며 관계식 시작은 저장 학습 중심값을 사용합니다.',
  '시험 확인 뒤 설계한 사후 탐색 모델입니다. 고장·공격 원인과 실제 차단 효과를 확정하지 않습니다.'
 ]);
 add('분석 범위와 한계',[
  ...(result.binary_source==='NF_then_Farm43'?['이진 탐지는 NF 사전 학습 후 Farm 추가 학습43차 모델입니다. 공격 유형은 A 원본의 참고 추정이며 Farm에서 유형 성능은 검증하지 않았습니다.']:[]),
  '이 보고서는 관측 한 건의 모델 결과입니다. 여러 장치·시간에 걸친 공격 전체나 실제 피해를 확인한 결과가 아닙니다.',
  '현재 입력에는 통신 본문이 없어 명령·스크립트·센서값의 진위를 직접 검사하지 못합니다. 구성도 위치는 파일의 장치 ID로 연결한 표시입니다.',
  obs.synthetic?'가상 파일의 장치 ID·관측 시간은 시연용 메타데이터입니다. 실장비 수집·현장 탐지 성능을 검증한 자료가 아닙니다.':'장치 ID와 관측 시간의 실제 출처·연결 관계는 별도로 확인해야 합니다.',
  'NIDS와 HIDS의 점수는 합산하지 않습니다. HIDS 결과가 준비되더라도 같은 장치·관측 구간인지 확인한 뒤 개별 결과를 나란히 해석해야 합니다.'
 ]);
 add('기술 상세 · 재현 확인용',[`모델: ${result.model_artifact_sha256??'미제공'}`,`입력: ${result.input_sha256??'미제공'}`,`실행 방식: ${result.execution_mode??'미제공'} / 입력 프로필: ${result.profile??'미제공'} / 처리 상태: ${row.status}`],'neutral',true);
 return {device,verdict,sections};
}
export function renderLiveReport(container,result){
 const report=liveReportSections(result),obs=result.observation??{},row=result.records[0];
 renderReportDocument(container,{title:'개별 관측 분석 보고서',subtitle:'네트워크 관측에 대한 모델 결과와 추가 확인 사항',meta:[['분석 대상',report.device],['관측 ID',obs.observation_id??row.row_id],['관측 시각',obs.observed_at],['입력 파일',result.filename??'미제공']],metrics:[['분석 관측','1건'],['NIDS 판정',report.verdict],['호스트 E1',result.hids_result?hidsText(result.hids_result):'미분석'],['설비 E2',result.equipment_result?hidsText(result.equipment_result):'미분석']],sections:report.sections});
}
