// 편집 기록. 기존 발표에 이미 적용됨. 재실행하면 중복 슬라이드가 생길 수 있음.
var edit=await artifactSession.run(async({presentation})=>{
const green='#123D32',muted='#527067',pale='#E5F0EA';
const text=(s,t,x,y,w,h,size=24,bold=false,color=green)=>s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:t,style:{fontFamily:'Malgun Gothic',fontSize:size,bold,color}}});
const set=(id,t)=>{presentation.resolve(id).text=t;};
const clear=s=>{for(const sh of [...s.shapes.items].slice(4))sh.delete();};
let s=presentation.slides.getItem(1);
set('sh/cfehcny5','스마트팜 확산은 운영 보안의 필요성을 키운다');
set('sh/dgny5szq','시장 성장 전망과 국내 보급 정책은 연결된 설비의 확대를 보여준다');
for(const sh of [...s.shapes.items].slice(4))sh.delete();
text(s,'스마트팜 시장 전망',72,300,680,45,27,true);
text(s,'민간 전망 · 억 달러',72,341,680,32,18,false,muted);
text(s,'국내 스마트농업 보급 목표',810,303,410,45,26,true);
text(s,'2029년 스마트온실 35%',810,377,410,50,27,true);
text(s,'주요 밭작물 주산지 20%',810,439,410,45,25,true);
text(s,'2025–2029년 기본계획\n달성 실적이 아닌 정책 목표',810,520,410,77,22);
set('sh/a9gzmhg3','출처: Research Nester 시장 전망 / 농림축산식품부 2025–2029년 기본계획 · 전망과 목표를 구분');
s.speakerNotes.text+='\n노션02 반영: 스마트농업은 센서 수집→판단 지원→정밀 작업의 흐름이다. 스마트온실35%, 주요밭작물주산지20%는2029목표다. 시장차트는 민간전망이다. https://www.korea.kr/news/policyNewsView.do?newsId=148938852';
s=presentation.slides.getItem(2);
set('sh/up0badgb','원격 접근과 관리 서비스의 장애가 측정·판단·제어에 영향을 줄 수 있다');
s.speakerNotes.text+='\n노션02: 국내 사례는 해킹 주장과 제어 영상 공개 보도다. 실제 작물 피해를 확인한 것으로 확대하지 않는다. 스위스 사례도 관리 데이터 장애와 일부 착유 지속을 구분한다. 우리모델의 해당사건 탐지성공 사례가 아니다.';
s=presentation.slides.getItem(3);clear(s);
set('sh/uxojy9kz','스마트팜은 측정·판단·작동이 연결된 시스템이다');
set('sh/vyxkrelk','온실·수직농장·노지·축산은 설비가 다르지만, 데이터와 제어가 운영을 잇는다');
const photo=s.images.items[0];if(photo)photo.position={left:72,top:310,width:450,height:240};
text(s,'유형마다 확인할 설비가 다르다',570,307,630,45,26,true);
text(s,'온실: 관수·환기 / 실내: 조명·양액\n노지: 원격 관수 / 축산: 급이·환기',570,369,630,95,25);
text(s,'우리 데모는 온실을 가정한다.\n모든 농장 유형의 검증 결과는 아니다.',570,480,630,75,22);
text(s,'센서 측정  →  통신·판단  →  제어기 작동  →  환경 변화',72,586,1136,50,27,true);
set('sh/wz610j2p','근거: 농림축산식품부 기본계획 / 김선집(2024) · 사진: Nova Ciencia 외부 온실 예시');
s.speakerNotes.text+='\n노션02의 스마트팜 유형과 운영 흐름을 반영. 온도 상승→값 전달→환기 명령→환경 변화 예시로 설명한다. 통신 문제·프로그램 문제·설비 이상은 각 단계에서 나타날 수 있다. https://www.mafra.go.kr/bbs/home/792/584835/download.do';
s=presentation.slides.getItem(4);clear(s);
set('sh/xknido3e','통신·프로그램·설비를 나누어 관측한다');
set('sh/ahwz2tkn','하나의 증상만으로 원인을 확정하기 어려워, 서로 다른 기록을 확인한다');
text(s,'NIDS · 통신',72,298,350,42,25,true);
text(s,'E1 · 호스트 프로세스',453,298,365,42,25,true);
text(s,'E2 · 센서·구동기',835,298,370,42,25,true);
for(const im of s.images.items)im.position={left:72,top:360,width:1136,height:235};
text(s,'패킷·바이트·시간',72,605,350,35,22);
text(s,'CPU·실행 상태',453,605,365,35,22);
text(s,'수위·온도·펌프',835,605,370,35,22);
set('sh/bi50byl8','E1은 호스트 내부, E2는 물리 계측·동작 관측 / 구성도는 수집 설계이며 HIDS 연결 완료가 아님');
s.speakerNotes.text+='\n실제Linux process CSV에는 로그인·파일변경·절대시각이 없다. E2는 물리계측과 동작을 분석하며 전통적인OS기반HIDS와 차이가 있다. 세 관측은 서로 다른질문에 답하며 시간순으로 겹친다는 이유만으로 공격 원인을 확정하지 않는다.';
s=presentation.slides.getItem(5);
set('sh/610nqtk3','경보와 설비 기록을 함께 확인하는 구조를 제안한다');
set('sh/w7yl0zi1','장치별 관측 범위가 달라도 각 결과의 출처·대상·상태를 보존한다');
s.speakerNotes.text+='\n노션02: 표준이 전혀 없다는 주장이 아니다. 공식계획에는 기존 장비·통신·데이터표준이 있으며 보급·확대가 과제다. 우리 제안은 운영 관측 화면과 연결 구조다. 관측 없음·입력 오류를 정상으로 표시하지 않는다. 운영자 조사 시간 개선은 향후 평가한다.';
const {slide:lim}=presentation.slides.insert({after:10});lim.background.fill='#F5F8F5';
text(lim,'12',72,38,100,36,22,true);
text(lim,'한계 및 향후 계획',72,98,1136,100,40,true);
text(lim,'현재 확인하지 못한 부분을 다음 검증의 목표로 연결한다',72,219,1136,65,25,false,muted);
const rows=[
['수집 환경·추출 방식 차이','동일 추출 기준의 스마트팜 자료로 재검증'],
['동일 사건의 세 관측 자료 부족','장치·시각·구간을 보존해 동시 로그 수집'],
['E1·E2 실행 모델 미연결','모델·전처리 인계 후 실제 입력과 결과 연결'],
['현장 업무 개선 효과 미검증','조사 시간·판단 정확도·관측 누락 변화 평가']];
text(lim,'현재 한계',72,307,480,40,26,true);text(lim,'향후 계획',655,307,550,40,26,true);
rows.forEach((r,i)=>{const y=365+i*65;text(lim,r[0],72,y,515,56,23);text(lim,'→',594,y,45,45,27);text(lim,r[1],655,y,553,56,23);});
text(lim,'현재 성과: 개별 탐지와 병렬 관측 구조 / 자동 원인 확정·피해 감소는 향후 검증',72,655,1136,45,17,false,muted);
lim.speakerNotes.text='NIDS는 고정 A 모델을 유지한다. 서로 다른CSV를 같은 사건처럼 연결하지 않는다. Linux process CSV에 절대시각이 없고 설비CSV의 시간대도 미확인이다. E1/E2는 연구요약만 수령하여 모델·추론코드 인계 후 재현한다. 최종목표는 운영자의 조사에 필요한 관측근거 제공이다.';
set('sh/xw7ed036','13');
return {edited:[2,3,4,5,6,12,13],slideCount:presentation.slides.items.length};
},{artifactRef:'artifact_external_bca62828-34db-4305-827d-090f79b851d2'});nodeRepl.write(edit);
