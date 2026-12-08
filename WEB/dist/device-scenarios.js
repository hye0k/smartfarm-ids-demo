import {DEVICES} from './devices.js';
const all=Object.keys(DEVICES),hosts=['gateway','server'],field=['temperature','humidity','irrigation','ventilation'];
const traffic='바이트·패킷·방향별 시간·프로토콜·TCP 상태의 조합';
export const DEVICE_SCENARIOS=[
 {id:'normal',title:'정기 측정·제어 통신',category:'정상 운영',devices:all,kind:'normal',story:'센서의 정기 전송과 정상 제어가 진행되는 상황입니다.',signs:'정상 작업 일정과 통신 기준선 비교',limit:'경보가 없다고 농장 전체의 안전이 보장되는 것은 아닙니다.'},
 {id:'tcp_flood',title:'TCP 연결 집중',category:'통신 방해',devices:all,kind:'trained',label:'ddos',story:'짧은 TCP 연결이 반복되거나 여러 출발지에서 통신이 집중되는 상황입니다.',signs:'TCP 플래그·윈도·패킷 수·방향별 지속시간',limit:'이 플로우 한 개만으로 분산 공격의 전체 출발지를 재구성하지는 않습니다.'},
 {id:'udp_flood',title:'UDP 패킷 집중',category:'통신 방해',devices:all,kind:'trained',label:'ddos',story:'장치가 과도한 UDP 트래픽의 대상이 되거나 전송에 가담하는 가상 상황입니다.',signs:'UDP 프로토콜·패킷 수·바이트·방향별 시간',limit:'통신량이 많은 정상 전송과 구분해야 하며 트래픽 양만으로 확정하지 않습니다.'},
 {id:'icmp_flood',title:'ICMP 요청 집중',category:'통신 방해',devices:['switch',...hosts],kind:'trained',label:'ddos',story:'지나치게 많은 ICMP 요청으로 통신 경로에 부담이 생기는 상황입니다.',signs:'ICMP 프로토콜·패킷 수·바이트·관측 시간',limit:'원본의 ICMP 유형·코드 전체를 현재 13개 피처로 분석하는 것은 아닙니다.'},
 {id:'http_flood',title:'관리 웹 요청 집중',category:'통신 방해',devices:['gateway','server'],kind:'trained',label:'ddos',story:'관리 웹에 요청이 몰려 정상 운영 화면의 접근이 어려워지는 가상 상황입니다.',signs:traffic,limit:'HTTP URL·요청 내용은 입력에 없습니다. HTTP flood라는 원인을 플로우만으로 확정하지 않습니다.'},
 {id:'mqtt_flood',title:'메시지 전송 집중',category:'통신 방해',devices:[...field,'gateway','server'],kind:'trained',label:'ddos',story:'센서 메시지나 브로커 통신이 급증하는 가상 상황입니다.',signs:traffic,limit:'현재 입력에는 MQTT 토픽·메시지 본문이 없습니다. 관측은 통신 패턴에 한정됩니다.'},
 {id:'dos_device',title:'단일 장치 서비스 방해',category:'통신 방해',devices:[...field,...hosts],kind:'trained',label:'dos',story:'선택한 장치의 서비스에 반복 통신이 집중되는 상황입니다.',signs:traffic,limit:'실제 관수·환기가 멈췄는지는 별도의 제어·운영 기록으로 확인해야 합니다.'},
 {id:'scan_port',title:'포트·연결 대상 탐색',category:'침입 징후',devices:['switch',...hosts],kind:'trained',label:'scanning',story:'여러 서비스나 연결 대상을 반복 탐색하는 가상 상황입니다.',signs:'짧은 플로우·방향별 패킷·TCP 상태',limit:'현재 모델은 IP·포트를 입력에서 제외합니다. 탐색 대상 목록을 직접 분석하는 모델은 아닙니다.'},
 {id:'password',title:'관리 계정 인증 시도',category:'침입 징후',devices:hosts,kind:'trained',label:'password',story:'관리 계정에 인증 시도가 반복되는 상황을 가정합니다.',signs:traffic,limit:'비밀번호·로그인 성공/실패 횟수는 플로우 입력에 없습니다. 인증 로그 확인이 필요합니다.'},
 {id:'backdoor',title:'의심스러운 원격 연결',category:'침입 징후',devices:hosts,kind:'trained',label:'backdoor',story:'예상하지 않은 원격 연결이 이어지는 가상 상황입니다.',signs:traffic,limit:'Backdoor 라벨은 학습 범주입니다. 특정 장치의 실제 악성코드 실행을 입증하는 결과는 아닙니다.'},
 {id:'ransomware',title:'악성코드 관련 통신',category:'침입 징후',devices:hosts,kind:'trained',label:'ransomware',story:'악성코드 실행과 관련된 네트워크 통신을 살펴보는 상황입니다.',signs:traffic,limit:'플로우로 파일 암호화나 랜섬웨어 실행 자체를 확인할 수 없습니다.'},
 {id:'injection',title:'관리 서비스 입력 공격',category:'웹 공격',devices:['server'],kind:'trained',label:'injection',story:'관리 서비스에 비정상적인 입력이 전달되는 가상 상황입니다.',signs:'관련 플로우의 통신량·시간·TCP 상태',limit:'SQL·명령 문자열이 없습니다. Injection 내용 검사는 별도 애플리케이션 로그가 필요합니다.'},
 {id:'xss',title:'관리 웹 스크립트 공격',category:'웹 공격',devices:['server'],kind:'trained',label:'xss',story:'관리 웹에 스크립트 공격이 시도되는 가상 상황입니다.',signs:'관련 플로우의 통신량·시간·TCP 상태',limit:'XSS 라벨로 학습했지만 스크립트 내용을 읽는 모델은 아닙니다.'},
 {id:'mitm',title:'중간 경로의 통신 변조',category:'위조·변조',devices:['switch',...hosts],kind:'limited',label:'mitm',story:'장치 사이 통신의 중간에서 내용이 바뀌는 상황을 가정합니다.',signs:'변조에 수반된 통신 패턴 변화가 있을 경우만 관측 후보',limit:'암호화·패킷 내용·ARP 변조를 현재 13개 피처로 검증하지 못합니다. MITM 학습 라벨과 내용 무결성 검증은 다릅니다.'},
 {id:'false_sensor',title:'정상처럼 보이는 가짜 측정값',category:'위조·변조',devices:['temperature','humidity'],kind:'unsupported',story:'장치가 정상 빈도·크기로 가짜 온도나 습도값을 보내는 상황입니다.',signs:'현재 입력으로 측정값의 진위를 직접 관측할 수 없음',limit:'센서값·물리 기준·메시지 무결성 정보가 없어 이 위조를 탐지한다고 주장할 수 없습니다.'},
 {id:'forged_command',title:'그럴듯한 가짜 제어 명령',category:'위조·변조',devices:['irrigation','ventilation','gateway'],kind:'unsupported',story:'정상 통신 형식을 유지한 채 가짜 급수·환기 명령이 전달되는 상황입니다.',signs:'현재 입력으로 명령의 정당성을 직접 판단할 수 없음',limit:'제어 명령·권한·상태 전이 정보가 필요합니다. 단순 플로우만으로는 부족합니다.'},
 {id:'sensor_fault',title:'센서 고장·측정 이상',category:'운영·수집 이상',devices:['temperature','humidity'],kind:'unsupported',story:'센서 측정값이 고장으로 잘못되거나 멈추는 상황입니다.',signs:'센서 측정·설치·전원 상태의 별도 점검 필요',limit:'현재 NIDS/HIDS가 센서 고장 원인을 판별하는 모델이라는 뜻은 아닙니다.'},
 {id:'normal_burst',title:'업데이트·자료 전송 증가',category:'정상 운영',devices:hosts,kind:'normal',story:'업데이트나 백업 때문에 통신량과 자원 사용이 높아지는 상황입니다.',signs:'정상 작업 일정과 통신·호스트 원본의 대조',limit:'정상 부하도 공격과 비슷한 패턴을 만들 수 있습니다. 오탐을 숨기지 않습니다.'},
 {id:'host_load',title:'CPU·프로세스 부하 증가',category:'운영·수집 이상',devices:hosts,kind:'host',story:'장치 내부 자원에 부하가 생겼지만 원인은 아직 모르는 상황입니다.',signs:'지원 호스트의 CPU·디스크·프로세스 지표',limit:'HIDS의 실제 모델·피처와 대조가 필요합니다. 부하 증가 자체가 공격의 증거는 아닙니다.'},
 {id:'hids_missing',title:'호스트 수집 기록 누락',category:'운영·수집 이상',devices:hosts,kind:'missing',story:'네트워크 기록은 있지만 호스트 기록이 들어오지 않는 상황입니다.',signs:'호스트 수집기·권한·관측 구간 확인',limit:'호스트 결과는 관측 없음으로 표시하고 유효한 NIDS 관측은 유지합니다.'},
 {id:'collector_error',title:'분석 실행 오류',category:'운영·수집 이상',devices:hosts,kind:'error',story:'호스트 분석 경로에서 입력·실행 오류가 발생하는 상황입니다.',signs:'실행 로그·입력 명세·의존성 확인',limit:'한쪽 실행 실패를 정상으로 바꾸거나 다른 결과로 덮어쓰지 않습니다.'}
];
export function scenariosForDevice(device){if(!DEVICES[device])throw Error('알 수 없는 장치');return DEVICE_SCENARIOS.filter(s=>s.devices.includes(device));}
export function buildDeviceDemo(device,id){
 const d=DEVICES[device],s=DEVICE_SCENARIOS.find(s=>s.id===id);
 if(!d||!s||!s.devices.includes(device))throw Error('이 장치에 제공하지 않는 시나리오');
 const host=hosts.includes(device),normal=s.kind==='normal',unsupported=s.kind==='unsupported';
 let nids={level:normal?'baseline':s.kind==='trained'?'trained':s.kind==='limited'?'limited':'context',title:normal?'정상 패턴과 비교':s.kind==='trained'?'관련 공격 범주의 플로우 분석':s.kind==='limited'?'통신 변화가 있을 때 제한적 관측':'통신 기록은 참고 관측',location:'스위치의 네트워크 수집 지점',evidence:s.signs,status:'observation_design'};
 let hids={level:host?'pending':'unavailable',title:host?'호스트 내부 기록 확인 설계':'이 장치의 호스트 입력은 미확보',location:host?d.name+'의 내부 지표 수집 지점':'게이트웨이·서버 관측이 별도로 필요',evidence:host?'CPU·디스크·프로세스 등 실제 모델 지원 지표 확인':'센서·제어기의 호스트 지표를 현재 확보했다고 가정하지 않음',status:host?'model_pending':'unavailable'};
 if(unsupported){nids={...nids,level:'unsupported',title:'현재 입력으로 직접 판별 불가',evidence:s.signs};hids={...hids,level:'unsupported',title:'원인 판별 정보가 별도로 필요',status:'unsupported'};}
 if(s.kind==='missing')hids={...hids,level:'unavailable',title:'호스트 관측 없음',status:'unavailable'};
 if(s.kind==='error')hids={...hids,level:'error',title:'호스트 분석 실행 오류',status:'error'};
 nids.title=d.name+' · '+s.title;
 nids.location=d.name+' 통신이 지나는 스위치 수집 지점';
 if(host)hids.evidence=d.name+'에서 '+s.title+' 상황과 내부 자원·프로세스 기록을 대조합니다. 지원 피처는 HIDS 전달 후 확정합니다.';
 return {contract_version:'device-scenario-demo-v1',demo_only:true,model_execution:false,device_id:device,device_name:d.name,scenario_id:s.id,scenario_title:s.title,category:s.category,story:s.story,nids,hids,attack_label:s.label??null,limitation:s.limit,highlight_nids:!unsupported&&s.kind!=='host',highlight_hids:host&&['trained','limited','host','normal'].includes(s.kind),evidence_note:s.label?'NF 학습 라벨에 포함된 범주입니다. 이 장치·시나리오의 실공격 탐지 성공을 뜻하지 않습니다.':'관측 설계·지원 범위를 설명하는 예시입니다.'};
}
