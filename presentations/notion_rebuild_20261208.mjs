const D='C:/Users/sinhy/OneDrive/바탕 화면/인지보/smartfarm-ids-demo/presentations/visuals_20261204/';
const C={ink:'#143F36',green:'#1D8067',mint:'#E8F3EE',blue:'#2B6D93',blueP:'#E9F1F8',amber:'#A26B21',amberP:'#FAF0DA',gray:'#58736C',white:'#FFFFFF',bg:'#F7FAF8'};
export async function rebuild({presentation,input}){
 const tx=(s,t,x,y,w,h,size=24,b=false,color=C.ink)=>s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:t,style:{fontFamily:'Malgun Gothic',fontSize:size,bold:b,color}}});
 const rect=(s,x,y,w,h,fill)=>s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none'}});
 const line=(s,x1,y1,x2,y2,color=C.green)=>rect(s,Math.min(x1,x2),Math.min(y1,y2),Math.max(3,Math.abs(x2-x1)),Math.max(3,Math.abs(y2-y1)),color);
 const box=(s,t,x,y,w,h,color=C.mint,size=24)=>{rect(s,x,y,w,h,color);tx(s,t,x+16,y+14,w-32,h-22,size,true);};
 const pic=(s,f,x,y,w,h,fit='contain')=>s.images.add({path:D+f,position:{left:x,top:y,width:w,height:h},fit,alt:f});
 const base=(s,i,title,sub,source)=>{
  for(const x of [...s.shapes.items,...s.images.items,...s.charts.items,...s.tables.items])presentation.delete(x.toSnapshot().aid);
  s.background.fill=C.bg;
  if(i>0)tx(s,'SMART FARM  /  '+String(i+1).padStart(2,'0'),64,34,1152,32,16,false,C.gray);
  tx(s,title,64,92,1152,82,38,true);tx(s,sub,64,185,1152,60,24,false,C.gray);
  if(i>0)tx(s,source,64,666,1152,34,13,false,C.gray);
 };
 for(const i of input.indices){while(presentation.slides.items.length<=i)presentation.slides.add({width:1280,height:720});const s=presentation.slides.getItem(i);
 if(i===0){
 base(s,i,'','','');pic(s,'greenhouse.png',700,0,580,720,'cover');
 tx(s,'미래 기업형 스마트팜',64,78,600,45,25,true,C.green);
 tx(s,'농장의 이상을\n한곳에서 살펴보는\n통합 관측 IDS',64,184,620,230,48,true);
 tx(s,'통신 · 호스트 프로그램 · 센서와 구동기',66,458,620,60,25);
 tx(s,'공유 노션의 문제 정의와 도메인 이해\n우리 NIDS·HIDS 연구 및 웹 시제품',66,553,600,80,22,false,C.gray);
 s.speakerNotes.text='한국어 검토 초안. 노션의 스마트팜→확산→보안문제→계층별관측 제안 순서로 전면 재구성했다. 모델링 결과는 프로젝트 원본 결과파일과 팀 README를 사용한다. 표지 사진은 대동애그테크 외부온실 예시이며 프로젝트 수집 현장이 아니다.';
 }
 if(i===1){
 base(s,i,'스마트팜은 데이터를 실제 농작업으로 연결한다','센서가 측정하고, 프로그램이 판단하고, 구동기가 환경을 바꾼다','출처: 농림축산식품부 2025–2029년 기본계획 / 스마트팜코리아 · 사진: 외부 온실 예시');
 pic(s,'sensor_greenhouse.jpg',64,270,500,280,'cover');
 tx(s,'스마트팜의 주요 유형',615,270,590,45,27,true);
 tx(s,'시설원예·온실    관수·환기\n실내·수직농장    조명·양액·공조\n노지·과수          토양·기상·원격 관수\n축산                 급이·환기·환경 감시',615,332,590,205,26);
 box(s,'센서 측정 → 데이터 전달·판단 → 제어 명령 → 설비 동작',64,576,1152,65,C.mint,26);
 s.speakerNotes.text='노션 Smart-Farm 정의와 시설원예·과수·축산 설명을 기반으로 했다. 농업생산성·품질 향상과 비용·노동 절감을 위한 ICT 활용이다. https://www.smartfarmkorea.net/contents/view.do?menuId=M11010101 . https://www.mafra.go.kr/bbs/home/792/584835/download.do . 우리 데모는 온실 가정이며 모든 유형의 성능을 검증한 것은 아니다.';
 }
 if(i===2){
 base(s,i,'연결된 농업 설비는 앞으로 더 늘어날 전망이다','민간 시장 전망과 국내 정책 목표가 스마트농업 확산 방향을 보여준다','출처: Research Nester 시장 전망 / 농림축산식품부 2025–2029년 기본계획');
 tx(s,'세계 스마트팜 시장 · 억 달러',64,274,670,45,27,true);
 s.charts.add('bar',{position:{left:64,top:342,width:680,height:270},categories:['2025','2035 전망'],series:[{name:'억 달러',values:[202.5,617.8],fill:C.green}],hasLegend:false,barOptions:{direction:'bar',grouping:'clustered'},dataLabels:{showValue:true,position:'outEnd',textStyle:{fontSize:21}},xAxis:{textStyle:{fontSize:22}},yAxis:{textStyle:{fontSize:16}},chartFill:'none',plotAreaFill:'none'});
 tx(s,'국내 보급 목표 · 2029년',805,280,410,45,26,true);
 tx(s,'스마트온실 35%',805,360,410,55,32,true,C.green);
 tx(s,'주요 밭작물 주산지 20%',805,438,410,55,27,true);
 tx(s,'확산을 지원하는 운영·보안 관측도\n함께 설계할 필요가 있다',805,535,410,90,23);
 s.speakerNotes.text='시장2025년202.5억/2035년617.8억달러, 민간전망이며 실제실적과 구분한다. CAGR2026–2035년11.8%. https://www.researchnester.com/kr/reports/smart-farms-market/4690 . 보급목표는달성실적아님 https://www.korea.kr/news/policyNewsView.do?newsId=148938852 . 시장성장만으로공격빈도증가를입증하지않는다.';
 }
 if(i===3){
 base(s,i,'농장 보안 사고는 운영 서비스의 문제가 된다','통신·관리 프로그램이 흔들리면 측정 확인과 제어 업무도 영향을 받을 수 있다','출처: 전자신문 2024.11.25 / Schweizer Bauer 2024.08.10 · 해당 사고의 모델 탐지 성공 사례가 아님');
 pic(s,'news_etnews.jpg',64,278,610,150);
 tx(s,'국내 스마트팜 원격 제어 관련 보도',64,453,610,43,26,true);
 tx(s,'해킹 주장 집단이 제어 영상을 공개\n비밀번호·외부 접근 관리의 필요성',64,513,610,95,25);
 pic(s,'news_swiss_headline.png',735,277,480,74);
 pic(s,'news_swiss_farm.png',735,375,480,230,'cover');
 s.speakerNotes.text='https://www.etnews.com/20241122000108 국내원격제어영상공개보도. 확인되지않은작물피해를추가하지않는다. 스위스낙농장관리PC데이터접근장애사례,일부착유기능은계속동작. https://api.swissmilk.ch/wp-content/uploads/2019/05/betriebsfuehrung-datensicherung-artikel-schweizer-bauer-10-8-2024-de.pdf . 단정적랜섬웨어가축피해인과나우리탐지성공을주장하지않는다.';
 }
 if(i===4){
 base(s,i,'한 종류의 기록만으로는 원인을 좁히기 어렵다','노션의 문제 제기: 통신·프로그램·설비를 따로 보면 관측 공백이 생긴다','근거: 노션02 도메인 이해 / 김선집(2024) 스마트팜 보안 위협·대응 / NIST SP800-94');
 const xs=[64,458,852],heads=['통신만 본다면','호스트만 본다면','설비만 본다면'],bodys=['어떤 통신이 의심스러운지 관측\n프로그램·실제 설비 상태는 별도','프로그램·CPU 상태를 관측\n여러 장치의 통신 흐름은 별도','수위·온도·동작 변화를 관측\n고장·공격 원인은 추가 조사'];
 xs.forEach((x,j)=>{box(s,heads[j],x,285,364,65,[C.blueP,C.mint,C.amberP][j],26);tx(s,bodys[j],x+12,384,345,150,25);});
 box(s,'우리 목표: 각 경보와 관측 공백을 함께 보여주어 운영자의 조사를 돕는다',64,567,1152,72,C.mint,27);
 s.speakerNotes.text='네트워크·호스트 결합 자체의 최초성을 주장하지 않는다. https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf . 기존표준과개별연구는존재하며보급·적용과다계층검증이과제다. 법과표준이전혀없다/대다수농가는보안없다라는미확인서술을쓰지않았다. 이상관측만으로공격과고장원인을확정하지않는다.';
 }
 if(i===5){
 base(s,i,'세 관측 경로를 나란히 두는 보안 구조를 제안한다','노션의 Ⓐ 제어기·Ⓒ 설비 역할을 반영한 관측 배치도','실선: 농장 운영 연결 / 색 선: 관측 전달 설계 · 실제 자동 수집과 E1·E2 실행 연결은 준비 단계');
 const cols=[{x:64,w:230,t:'Ⓒ 센서·구동기',sub:'온습도·수위·토양\n펌프·조명',c:C.amberP},{x:371,w:230,t:'Ⓐ 제어기',sub:'Linux 실행 환경\n프로세스·CPU',c:C.mint},{x:678,w:230,t:'스위치·GW',sub:'통신 중계\n관측 포트·미러링',c:C.blueP},{x:985,w:230,t:'관리 서버',sub:'운영 화면·저장\n원격 관리',c:C.mint}];
 cols.forEach((n,j)=>{box(s,n.t,n.x,275,n.w,58,n.c,23);tx(s,n.sub,n.x+12,348,n.w-24,72,21);if(j<3)tx(s,'↔',n.x+n.w+14,291,52,42,30,true,C.gray);});
 // Each source feeds its own detector. Lines do not imply attack propagation.
 line(s,179,425,179,470,C.amber);line(s,486,425,486,470,C.green);line(s,793,425,793,470,C.blue);
 box(s,'E2 설비 IDS',64,478,230,68,C.amberP,25);
 box(s,'E1 호스트 IDS',371,478,230,68,C.mint,25);
 box(s,'NIDS · A',678,478,230,68,C.blueP,25);
 tx(s,'측정값·동작',64,438,230,32,17,false,C.amber);
 tx(s,'프로세스 기록',371,438,230,32,17,false,C.green);
 tx(s,'네트워크 flow',678,438,230,32,17,false,C.blue);
 tx(s,'별도 분석 환경\n모델 실행',985,485,230,70,22,true);
 [179,486,793].forEach(x=>line(s,x,547,x,574,C.gray));line(s,179,574,1100,574,C.gray);line(s,1100,574,1100,592,C.gray);
 box(s,'공통 관측 화면 · 개별 경보 · 시간·장치·출처 · 보고서',64,599,1152,52,C.mint,23);
 s.speakerNotes.text='토폴로지는공유노션의Ⓐ제어기호스트E1/Ⓒ설비E2역할을그림으로새로제작했다. NIDS는스위치등관측지점에서흐름을확보한다. 실선운영경로와색관측선은실제설치완료/공격진행을뜻하지않는다. 각모델은별도분석환경에서실행한다. 지원장치/OS와실제수집가능성은인계후검수. E2는물리계측기반이상분석으로OS호스트관측과구분한다. 점수가중합/최종통합공격판정없음.';
 }
 if(i===6){
 base(s,i,'NIDS는 범용 자료를 스마트팜에 적용해 비교했다','XGBoost로 정상·공격을 판정하고, 공격인 행의 유형을 분류한다','원본: NF-ToN-IoT-v2 / Farm-Flow PCAP 재추출 · 현재 운영: A 이진·공격 유형 모델');
 box(s,'NF-ToN-IoT-v2',64,286,490,65,C.blueP,29);tx(s,'범용 IoT 공격 flow\n기존 A 모델 개발 자료',78,380,465,90,26);
 box(s,'Farm-Flow',655,286,560,65,C.mint,29);tx(s,'원본 PCAP → NFStream → 공통 입력\n스마트팜 외부 평가·별도 추가학습 비교',669,380,530,100,25);
 box(s,'공통 13개 입력',64,519,1152,55,C.mint,25);
 tx(s,'프로토콜 · 양방향 바이트·패킷·시간 · 최대 패킷 길이 · TCP 플래그·윈도',76,598,1130,45,23);
 s.speakerNotes.text='방향정의와플로우분할규칙이완전히동일한추출기라는보장은없다. 원본없는정보를0으로생성하지않는다. 공통13개는이름뿐아니라의미·단위·플래그하위8비트정책을확인했다. 기본A서비스와43차NF→Farm추가학습연구는구분한다. NF공식UQ자료와Farm저자PCAP출처는docs/DATA_SOURCES.md참조. 시험정답참고충돌제거와시험반복노출한계는12쪽에서설명한다.';
 }
 if(i===7){
 base(s,i,'범용 자료 활용 후 공격 누락이 줄어든 구간을 확인했다','동일 Farm 시험 198,968행에서 비교한 별도 연구 결과다','근거: 43차 results.json · 시험 공격 비중98.06% · 배포 A 교체 아님, 새 농장 독립 검증 아님');
 const vals=[[95.02,94.98,99.94],[98.66,98.76,99.87]];
 s.charts.add('bar',{position:{left:64,top:280,width:790,height:310},categories:['정확도','공격 재현율','공격 정밀도'],series:[{name:'Farm만 학습',values:vals[0],fill:'#A0BCAF'},{name:'NF 사전학습 + Farm 추가학습',values:vals[1],fill:C.green}],hasLegend:true,barOptions:{direction:'column',grouping:'clustered'},dataLabels:{showValue:true,numberFormatCode:'0.00"%"',position:'outEnd',textStyle:{fontSize:17}},xAxis:{textStyle:{fontSize:20}},yAxis:{min:0,max:100,majorUnit:20,numberFormatCode:'0"%"',textStyle:{fontSize:16}},legend:{position:'bottom'},chartFill:'none',plotAreaFill:'none'});
 tx(s,'놓친 공격',910,296,300,45,26,true);tx(s,'9,793 → 2,419',910,367,300,60,29,true,C.green);tx(s,'7,374행 감소',910,453,300,55,28,true);
 tx(s,'운영 모델은 고정 A\nB·추가학습은 연구 기록',910,548,300,78,21);
 s.speakerNotes.text='farm_only TN3758 FP108 FN9793 TP185309, nf_then_farm TN3622 FP244 FN2419 TP192683. Precision=TP/(TP+FP). 연구후보는사전학습이력과추가트리수도다르므로사전학습의순수효과로단정하지않는다. 정상FAR2.79→6.31%악화. 시험입력66.34%학습에도있음. 기존시험반복노출/표본선정편향존재. 현재고정A의새성능표로대체하지않는다.';
 }
 if(i===8){
 base(s,i,'HIDS는 호스트 보안과 설비 상태로 나누어 연구했다','서로 다른 자료·평가 방식의 결과이며, 현재는 팀 보고 결과를 반영한다','출처: 팀 GitHub README 339e7c9 / 모델·추론 코드·개별 예측 인계 후 재현 예정');
 box(s,'E1 · 호스트 보안',64,280,550,62,C.mint,29);box(s,'E2 · 설비 상태',665,280,550,62,C.amberP,29);
 tx(s,'ToN_IoT Linux · 90,112행\n프로세스·CPU·실행 상태\n프로그램(CMD) 단위로 평가 분리',80,372,520,148,25);
 tx(s,'Smart-Farm-IDS · 172,800행\n수위·온도·펌프·환경 측정\n과거 학습 → 다음 시간 블록 시험',681,372,520,148,25);
 tx(s,'AE 주 모델 / AE+RF 개선 후보',80,545,520,42,24,true);
 tx(s,'Gradient Boosting',681,545,520,42,24,true);
 tx(s,'재현율 34% / 후보 43%',80,604,520,40,25,true,C.green);
 tx(s,'행 재현율 31.7% · 설정 FAR 1%',681,604,520,40,24,true,C.amber);
 s.speakerNotes.text='E1공식주모델AE재현율0.34,후보ens_mean0.43. 사전채택기준미달로후보를주모델로바꾸지않음. E2GB재현율0.317은FAR1%운영점의행단위지표이며10초이상구간69.4%와동일지표아님. 입력원본을직접검사했지만모델실행재현전이므로팀보고로표시. LinuxCSV절대시각없음. 1%유병률정밀도0.49주장은산술불일치가능성이있어미사용.';
 }
 if(i===9){
 base(s,i,'함께 보여주는 것과 같은 사건으로 묶는 것은 다르다','동일 장치·시각·출처의 근거가 있을 때 연관성을 조사한다','실제 동시 수집 검증은 향후 과제 / 팀의 합성 연결 실험을 실제 농장 통합 성능으로 사용하지 않음');
 const rows=[['NIDS','flow 기반 경보·추정 공격 유형',C.blueP],['E1 호스트','프로그램 활동의 이상 점수',C.mint],['E2 설비','센서·구동기 상태의 이상',C.amberP]];
 rows.forEach((r,j)=>{box(s,r[0],64,285+j*102,240,70,r[2],26);tx(s,r[1],347,302+j*102,780,55,27);});
 box(s,'시간 · 장치 · 원본 출처를 보존 → 운영자 조사 · 개별 결과 보고서',64,600,1152,52,C.mint,24);
 s.speakerNotes.text='원본들은같은사건동시기록아님. 라벨이나행번호만으로연결불가. 합성연결실험은팀연구이며실탐지기2.7%,완벽탐지100%로보고. 이를현재서비스통합성능/인과증거로사용하지않는다. 우리제품의필수범위는병렬관측,단일가중최종판정없음.';
 }
 if(i===10){
 base(s,i,'프로그램은 입력부터 개별 결과·보고서까지 연결한다','현재는 파일 입력, 향후에는 장치별 수집기가 같은 형식으로 자동 전달한다','자체 웹 실제 A 추론 캡처 · Farm100 판정 분포: 경보39 / 경보없음61 / 보류0');
 pic(s,'web_intake.jpg',64,280,540,300);
 pic(s,'web_report.jpg',665,280,550,300);
 tx(s,'수동 입력 → NIDS 실제 실행',64,602,550,43,25,true);
 tx(s,'장치·시간·상태 → JSON·PDF 보고서',665,602,550,43,25,true);
 s.speakerNotes.text='우리웹실제캡처. A이진·유형모델을브라우저worker에서실행한다. Farm10039/61/0은판정분포이며정확도아님. E1/E2연구요약과실제추론을구분한다. 자동수집기·영속저장·HIDS실모델미연결. 입력메타데이터장치매핑을실제공격자/피해장비식별로해석하지않는다.';
 }
 if(i===11){
 base(s,i,'한계 및 향후 계획','현재 확인하지 못한 부분을 다음 검증의 목표로 연결한다','한계와 후속 계획을 분리해 기록 · 모델·분할을 시험 결과에 맞춰 재조정하지 않음');
 const a=[['원본 환경·추출 방식의 차이','같은 추출 기준의 스마트팜 자료로 검증'],['반복 입력·평가 표본 선정의 편향','사전 고정한 별도 수집·평가 자료 확보'],['동일 사건의 세 관측 기록 부족','장치·시각·구간을 보존해 동시 로그 수집'],['E1·E2 미연결 / 현장 효과 미검증','실행 모델 인계·재현 후 운영자 시험']];
 tx(s,'현재 한계',64,277,520,43,26,true);tx(s,'향후 계획',665,277,550,43,26,true);
 a.forEach((r,j)=>{tx(s,r[0],64,352+j*70,525,62,23);tx(s,'→',604,352+j*70,45,50,28);tx(s,r[1],665,352+j*70,550,62,23);});
 s.speakerNotes.text='NIDS시험정답을참고한충돌그룹제거/반복시험노출,자료간입력반복과방향·분할차이,합성다계층자료한계를명시한다. 실험선택의목적과대가를함께설명하고독립검증완료로부풀리지않는다. 실제현장원인진단·자동차단·피해감소는검증전이다.';
 }
 if(i===12){
 base(s,i,'농장의 이상을 조사할 수 있는 기반을 제안한다','통신 경보·프로그램 활동·설비 변화를 같은 화면에서 확인한다','코드·원본 데이터 출처: https://github.com/hye0k/smartfarm-ids-demo/tree/project/joint-v2');
 tx(s,'누가 쓰나',64,289,315,50,29,true);tx(s,'농장 운영자\n설비 유지보수 담당\n보안 관제 담당',64,373,315,165,28);
 tx(s,'우리가 만든 것',455,289,345,50,29,true);tx(s,'범용 자료 활용 비교\nNIDS 실제 추론\n개별 관측·보고서 구조',455,373,345,165,27);
 tx(s,'다음에 검증할 것',880,289,335,50,29,true);tx(s,'동시 로그 수집\n호스트·설비 모델 연결\n조사 시간·판단 변화',880,373,335,165,27);
 box(s,'AI는 의심 신호와 근거를 제공하고, 사람은 조사와 대응을 결정한다',64,586,1152,65,C.mint,27);
 s.speakerNotes.text='사회적기여는현재입증된피해감소수치가아니라실제이용주체와조사과정에맞춘관측구조제안이다. 목표는농장운영을이해하는보안서비스설계이며알고리즘순위만을결론으로삼지않는다. 소스코드/원본데이터출처는팀GitHub https://github.com/hye0k/smartfarm-ids-demo/tree/project/joint-v2 .';
 }
 }
 return {rebuilt:input.indices.map(i=>i+1),slides:presentation.slides.items.length};
}

