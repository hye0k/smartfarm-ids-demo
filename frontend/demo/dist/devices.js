export const DEVICES = {
 temperature:{name:'온도 센서',id:'SF-TEMP-01',icon:'thermometer',kind:'환경 센서',description:'온실의 온도를 측정해 전달하는 가상 장비입니다. 온도값만으로 사이버 공격이나 센서 고장을 판별하지 않습니다.'},
 humidity:{name:'습도 센서',id:'SF-HUM-01',icon:'droplet',kind:'환경 센서',description:'온실의 습도를 측정하는 가상 장비입니다. 현재 NIDS의 13개 입력에는 습도 측정값이 포함되지 않습니다.'},
 irrigation:{name:'관수 제어기',id:'SF-WATER-01',icon:'water',kind:'환경 제어기',description:'급수 장치와 연결된 가상 제어기입니다. 웹사이트는 급수를 제어하거나 장비를 차단하지 않습니다.'},
 ventilation:{name:'환기 제어기',id:'SF-FAN-01',icon:'fan',kind:'환경 제어기',description:'환풍 장치와 연결된 가상 제어기입니다. 경고 표시는 시나리오 설명용이며 실제 감염 위치의 증거가 아닙니다.'},
 switch:{name:'스위치',id:'SF-SW-01',icon:'switch',kind:'네트워크 장비',description:'현장 장비의 통신을 연결합니다. NIDS는 여기서 수집했다고 가정한 패킷·flow 기록을 분석합니다.'},
 gateway:{name:'게이트웨이',id:'SF-GW-01',icon:'gateway',kind:'연결 장비',description:'현장 장비와 관리 서버 사이의 데이터를 전달합니다. 두 관측을 별도 경로에서 수집하고 결과의 출처를 구분합니다.'},
 server:{name:'관리 서버',id:'SF-SRV-01',icon:'server',kind:'관리 장비',description:'데이터를 저장하고 관리하는 가상 서버입니다. HIDS는 선언한 관측 대상의 내부 지표를 사용하며, 모든 센서 안에서 실행되는 것은 아닙니다.'}
};
