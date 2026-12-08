export async function revise({presentation}){
 const C={bg:'#F7FAF8',ink:'#143F36',gray:'#58736C',wire:'#9BB3A8',green:'#1D8067',blue:'#2B6D93',amber:'#A26B21',mint:'#E8F3EE',bp:'#E9F1F8',ap:'#FAF0DA'};
 const tx=(s,t,x,y,w,h,z=23,b=false,color=C.ink)=>s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none'},text:{text:t,style:{fontSize:z,bold:b,color}}});
 const rect=(s,x,y,w,h,f)=>s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:f,line:{fill:'none'}});
 const ellipse=(s,x,y,w,h,f)=>s.shapes.add({geometry:'ellipse',position:{left:x,top:y,width:w,height:h},fill:f,line:{fill:'none'}});
 const line=(s,x1,y1,x2,y2,c=C.wire,w=4)=>rect(s,Math.min(x1,x2),Math.min(y1,y2),Math.max(w,Math.abs(x2-x1)),Math.max(w,Math.abs(y2-y1)),c);
 const dash=(s,x1,y1,x2,y2,c)=>{let length=Math.abs(x2-x1)||Math.abs(y2-y1);for(let p=0;p<length;p+=15){let q=Math.min(p+8,length);if(x1===x2)line(s,x1,y1+p,x2,y1+q,c,2);else line(s,x1+p,y1,x1+q,y2,c,2);}};
 const clear=s=>{for(const e of [...s.shapes.items,...s.images.items,...s.charts.items,...s.tables.items])presentation.delete(e.toSnapshot().aid);};
 const base=(s,n,title,sub,footer)=>{clear(s);s.background.fill=C.bg;tx(s,'SMART FARM  /  '+n,64,34,1152,32,16,false,C.gray);tx(s,title,64,92,1152,82,38,true);tx(s,sub,64,185,1152,60,24,false,C.gray);tx(s,footer,64,666,1152,34,13,false,C.gray);};
 const badge=(s,t,x,y,w,c)=>{rect(s,x,y,w,52,c);tx(s,t,x+12,y+11,w-24,35,22,true);};
 let s=presentation.slides.getItem(5);
 base(s,'06','스마트팜 네트워크와 세 관측 지점','장치가 연결되는 경로와 각 IDS가 기록을 받는 위치를 구분한다','실선: 장치 연결 / 점선: 관측 전달 설계 · 자동 수집·E1/E2 실모델 미연결 / GW=게이트웨이');
 rect(s,64,264,450,276,C.mint);rect(s,540,264,675,276,C.bp);
 tx(s,'재배·제어 영역',78,269,350,30,18,true,C.green);tx(s,'네트워크·관리 영역',554,269,350,30,18,true,C.blue);
 // Physical links first, behind native device symbols.
 line(s,158,336,248,336);line(s,158,460,248,460);line(s,248,336,248,460);line(s,248,395,400,395);
 line(s,400,395,650,395);line(s,650,395,880,395);line(s,880,395,1110,395);line(s,880,315,880,395);
 // Sensor: thermometer.
 rect(s,97,310,60,55,'#FFFFFF');rect(s,122,317,8,25,C.green);ellipse(s,117,337,18,18,C.green);
 tx(s,'Ⓒ 환경 센서',80,369,190,36,21,true);
 // Actuator: pump / valve symbol.
 rect(s,97,431,60,55,'#FFFFFF');ellipse(s,111,442,31,31,C.amber);rect(s,100,455,52,5,C.amber);
 tx(s,'Ⓒ 펌프·구동기',80,495,190,36,21,true);
 // Controller.
 rect(s,362,355,76,78,'#FFFFFF');rect(s,375,369,50,31,C.green);rect(s,376,410,9,8,C.green);rect(s,391,410,9,8,C.green);rect(s,406,410,9,8,C.green);
 tx(s,'Ⓐ 제어기',341,448,160,36,22,true);tx(s,'프로세스·CPU',338,484,180,31,18,false,C.gray);
 // Switch.
 rect(s,611,369,78,55,'#FFFFFF');for(let j=0;j<5;j++)rect(s,621+j*12,389,7,16,C.blue);
 tx(s,'스위치',602,448,160,36,22,true);tx(s,'관측 포트',596,484,180,31,18,false,C.gray);
 // Gateway and server.
 rect(s,843,360,74,65,'#FFFFFF');line(s,855,360,855,344,C.blue,3);line(s,902,360,902,344,C.blue,3);rect(s,854,390,50,8,C.blue);
 tx(s,'GW',849,448,100,36,22,true);
 for(let j=0;j<3;j++){rect(s,1076,350+j*27,70,22,'#FFFFFF');rect(s,1085,357+j*27,7,7,C.green);line(s,1100,361+j*27,1136,361+j*27,C.green,2);}
 tx(s,'관리 서버',1050,448,170,36,22,true);
 ellipse(s,826,275,110,40,'#FFFFFF');tx(s,'외부망',841,278,90,32,21,true,C.blue);
 // Observation taps use dashed colored paths, not in-line network appliances.
 dash(s,90,408,90,564,C.amber);dash(s,90,408,150,408,C.amber);
 dash(s,450,415,450,564,C.green);dash(s,438,415,450,415,C.green);
 dash(s,708,416,708,564,C.blue);dash(s,689,416,708,416,C.blue);
 badge(s,'E2 · 설비 측정·동작',64,577,264,C.ap);
 badge(s,'E1 · 제어기 내부 기록',350,577,282,C.mint);
 badge(s,'NIDS · 통신 flow',654,577,264,C.bp);
 tx(s,'별도 분석 서버에서\n세 모델 병렬 실행',965,580,250,62,21,true);
 s.speakerNotes.text='노션의Ⓐ제어기/E1과Ⓒ센서·구동기/E2를반영한네트워크토폴로지다. 실선은장치연결,색점선은관측전달설계. NIDS는스위치의관측포트등에서통신을받고모델을직렬로넣지않는다. E1은지원제어기의실제프로세스·CPU기록, E2는설비측정·동작정보를받는다. 모델은별도분석서버에서실행. 모든장비자동수집이나E1/E2모델연결완료를뜻하지않는다.';
 s=presentation.slides.getItem(9);
 base(s,'10','분석가는 세 로그를 나란히 비교할 수 있다','자동으로 묶지 않고, 분석가가 시각·장치·출처를 함께 확인한다','설명용 로그 배치 예시 · 실제 동시 사건·실모델 결과 아님 / 자동 사건 연결·원인 확정 기능은 제공하지 않음');
 const cards=[
 {x:64,title:'NIDS · 네트워크',color:C.bp,lines:['10:00:02  GW-01','공격 의심 · 추정 DoS','','10:00:12  GW-01','새 통신 관측 수신']},
 {x:458,title:'E1 · 호스트',color:C.mint,lines:['10:00:05  CTRL-01','CPU·프로세스 변화','','10:00:16  CTRL-01','호스트 경보']},
 {x:852,title:'E2 · 설비',color:C.ap,lines:['10:00:08  TANK-01','수위 변화','','10:00:20  PUMP-01','동작 상태 변화']}];
 cards.forEach(c=>{badge(s,c.title,c.x,278,364,c.color);tx(s,c.lines.join('\n'),c.x+15,358,340,194,23);});
 badge(s,'분석가: 시간 범위 선택 → 장치 관계·기록 비교 → 추가 조사와 판단',64,580,1152,C.mint);
 s.speakerNotes.text='세로그를독립적으로나란히보는기능을목표로한다. 화면의시각과장치ID/내용은설명용가상예시이고실제동시수집공격사건이아니다. 실제데이터에시각이없으면없음으로표시한다. 분석가는시간대·출처·장치관계를확인하고추가자료로조사한다. 자동연결·인과추정·최종공격확정·점수가중판정을제공하는것이아니다.';
 // Keep the existing conclusion and move limitations after it, once.
 const slides=presentation.slides.items;const lim=slides.find(x=>x.shapes.items.some(sh=>sh.toSnapshot().text==='한계 및 향후 계획'));
 const order=slides.filter(x=>x.id!==lim.id).map(x=>x.id);order.push(lim.id);presentation.slides.reorder(order);
 for(let i=1;i<presentation.slides.items.length;i++){const sl=presentation.slides.getItem(i);for(const sh of sl.shapes.items){const t=sh.toSnapshot().text||'';if(t.startsWith('SMART FARM  /'))sh.text='SMART FARM  /  '+String(i+1).padStart(2,'0');}}
 return {slides:presentation.slides.items.length,last:lim.id};
}

