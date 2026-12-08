import {validateOutputResult} from './output-result.js';

export const DEVICES = {
 temperature:{name:'온도 센서',id:'SF-TEMP-01',icon:'thermometer',kind:'환경 센서',description:'온실의 온도를 측정해 전달하는 가상 장비입니다. 온도값만으로 사이버 공격이나 센서 고장을 판별하지 않습니다.'},
 humidity:{name:'습도 센서',id:'SF-HUM-01',icon:'droplet',kind:'환경 센서',description:'온실의 습도를 측정하는 가상 장비입니다. 현재 NIDS의 13개 입력에는 습도 측정값이 포함되지 않습니다.'},
 irrigation:{name:'관수 제어기',id:'SF-WATER-01',icon:'water',kind:'환경 제어기',description:'급수 장치와 연결된 가상 제어기입니다. 웹사이트는 급수를 제어하거나 장비를 차단하지 않습니다.'},
 ventilation:{name:'환기 제어기',id:'SF-FAN-01',icon:'fan',kind:'환경 제어기',description:'환풍 장치와 연결된 가상 제어기입니다. 경고 표시는 시나리오 설명용이며 실제 감염 위치의 증거가 아닙니다.'},
 switch:{name:'스위치',id:'SF-SW-01',icon:'switch',kind:'네트워크 장비',description:'현장 장비의 통신을 연결합니다. NIDS는 여기서 수집했다고 가정한 패킷·flow 기록을 분석합니다.'},
 gateway:{name:'게이트웨이',id:'SF-GW-01',icon:'gateway',kind:'연결 장비',description:'현장 장비와 관리 서버 사이의 데이터를 전달합니다. 네트워크 관측과 호스트 관측은 같은 사건에 연결돼야 합니다.'},
 server:{name:'관리 서버',id:'SF-SRV-01',icon:'server',kind:'관리 장비',description:'데이터를 저장하고 관리하는 가상 서버입니다. HIDS는 선언한 관측 대상의 내부 지표를 사용하며, 모든 센서 안에서 실행되는 것은 아닙니다.'}
};

// Illustrative fixtures only: no real model execution, attack packets or measured outcomes.
export const SCENARIOS = [
 {id:'normal',title:'정상 통신',icon:'leaf',subtitle:'일상적인 측정값 전송',category:'정상 예시',n:.12,h:.16,targets:[],story:'센서 측정값이 게이트웨이를 거쳐 관리 서버로 전달되는 상황입니다.',steps:['가상의 정상 통신 기록 선택','네트워크·호스트 예시 점수 확인','정해진 예시 비중으로 판단'],advice:['운영 기록과 관측 시간을 확인하세요.','공격 경보가 없다는 결과가 모든 장비의 안전을 보장하지는 않습니다.']},
 {id:'ddos',title:'DDoS 의심',icon:'network',subtitle:'여러 출발지의 통신 집중',category:'공격 상황 예시',n:.94,h:.83,targets:['gateway','server'],story:'여러 장비의 통신이 게이트웨이와 서버에 집중되는 가상 상황입니다. 실제 트래픽을 발생시키지 않습니다.',steps:['통신 집중 상황의 예시 기록 선택','네트워크·호스트 예시 점수 확인','가중 최종 경고 표시'],advice:['해당 시간대의 통신량·출발지와 정상 작업 일정을 비교하세요.','담당자에게 관측 기록을 전달하고 공격 여부를 추가 확인하세요.']},
 {id:'scanning',title:'Scanning 의심',icon:'scan',subtitle:'여러 연결 대상 탐색',category:'공격 상황 예시',n:.82,h:.36,targets:['gateway'],story:'여러 연결 대상을 탐색하는 상황을 표현합니다. 이 화면의 점수는 Scanning을 식별한 실제 모델 출력이 아닙니다.',steps:['반복 연결 시도의 예시 기록 선택','서로 다른 두 관측 점수 확인','최종 경고 기준과 비교'],advice:['관리 도구의 정상 점검인지 먼저 확인하세요.','원본 연결 기록과 대상 범위를 보안 담당자와 함께 검토하세요.']},
 {id:'password',title:'비밀번호 공격 의심',icon:'key',subtitle:'인증 시도가 반복되는 상황',category:'공격 상황 예시',n:.74,h:.65,targets:['server'],story:'인증 시도가 반복되는 가상 상황입니다. flow 기반 NIDS만으로 실패한 로그인 횟수나 비밀번호 내용을 알 수는 없습니다.',steps:['인증 시도 상황을 가상 구성도에 표시','네트워크·호스트 예시 점수 확인','최종 의심 경고와 확인 항목 표시'],advice:['실제 인증 로그에서 실패·성공과 계정을 확인하세요.','정상 운영 작업 여부를 확인한 뒤 담당자에게 전달하세요.']},
 {id:'disagreement',title:'판단이 다른 경우',icon:'balance',subtitle:'NIDS는 높고 HIDS는 낮음',category:'결합 방식 예시',n:.83,h:.13,targets:[],story:'NIDS 점수는 높고 HIDS 점수는 낮은 예시입니다. 한쪽 점수만으로 최종 판정을 정하지 않는 방식을 보여줍니다.',steps:['동일 사례의 서로 다른 두 예시 점수 확인','NIDS 60%·HIDS 40% 적용','예시 기준 0.60과 비교'],advice:['서로 다른 관측 결과와 원본 근거를 확인하세요.','이 예시는 통합이 실제 오탐을 줄였다는 성능 증거가 아닙니다.']},
 {id:'load',title:'장비 부하 증가',icon:'cpu',subtitle:'원인이 바로 드러나지 않는 변화',category:'관측 해석 예시',n:.28,h:.86,targets:[],story:'호스트 부하는 높지만 네트워크 점수는 낮은 상황입니다. 정상 작업·공격·고장 중 어느 원인인지 이 점수만으로 확정하지 않습니다.',steps:['부하 증가 상황의 예시 기록 선택','관측 위치에 따른 점수 차이 확인','최종 경보와 원인 판별을 구분'],advice:['백업·업데이트 등 정상 작업 일정을 확인하세요.','호스트 로그와 자원 기록을 추가 확인하세요.']},
 {id:'missing',title:'호스트 관측 누락',icon:'unplug',subtitle:'한쪽 입력이 없는 경우',category:'오류 처리 예시',n:.87,h:null,targets:['gateway'],story:'네트워크 기록은 있지만 같은 사건의 호스트 관측이 없는 상황입니다. 남은 점수만으로 최종 판정을 만들지 않습니다.',steps:['네트워크 예시 점수 확인','호스트 관측 없음 확인','최종 판단 보류'],advice:['호스트 관측 수집·시각·사건 연결을 확인하세요.','필수 입력을 0이나 평균으로 만들어 넣지 마세요.']},
 {id:'sensor',title:'센서 이상 상황',icon:'thermometer',subtitle:'현재 모델의 지원 범위 확인',category:'범위 안내 예시',n:null,h:null,targets:['temperature'],story:'온도 측정값 이상만으로는 현재 두 IDS에 필요한 입력을 만들 수 없습니다. 센서 고장 원인을 탐지했다는 뜻이 아닙니다.',steps:['센서 측정 이상을 가상 구성도에 표시','필요한 네트워크·호스트 관측 없음 확인','원인 확정 없이 판단 보류'],advice:['센서 측정·설치 상태를 담당자가 별도로 확인하세요.','현재 시스템은 센서 고장과 공격의 원인을 판별하지 않습니다.']}
];

export function buildScenarioResult(id) {
 const scenario=SCENARIOS.find(s=>s.id===id);if(!scenario)throw new Error('알 수 없는 시나리오입니다.');
 const event='demo:'+id,w=.6,t=.6;
 const evidence={};for(const [modality,score] of [['nids',scenario.n],['hids',scenario.h]])evidence[modality]={event_id:event,observation_id:event+':'+modality,status:score===null?'unavailable':'ok',attack_score:score,attack_type:null};
 const valid=scenario.n!==null&&scenario.h!==null,score=valid?w*scenario.n+(1-w)*scenario.h:null;
 const detected=valid?score>=t:null;
 return validateOutputResult({contract_version:'output-fusion-v1',evaluation_id:'illustrative-only-not-model-evaluation',demo_only:true,final_results:[{event_id:event,weights:{nids:w,hids:1-w},threshold:t,combined_score:score,attack_detected:detected,final_label:valid?(detected?'attack_suspected':'no_attack_alarm'):'insufficient_evidence',evidence}]});
}

export function visualTargets(result,scenario) {
 if(result?.demo_only!==true||!scenario)return [];
 return [...scenario.targets];
}
