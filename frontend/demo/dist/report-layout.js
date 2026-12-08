const make=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n;};
const block=(tag,text,kind,cls)=>{const n=make(tag,text,cls);n.dataset.reportBlock=kind;return n;};
export function renderReportDocument(container,{title='관측 분석 보고서',subtitle='스마트팜 통합 관측 시스템',meta=[],metrics=[],sections=[],generatedAt=new Date()}={}){
 const host=container;host.replaceChildren();host.classList.remove('report-document');container=make('article',undefined,'report-document');host.append(container);
 const issued=new Date(generatedAt),stamp=issued.toLocaleString('ko-KR',{hour12:false}),id='SF-'+issued.toISOString().replace(/[-:TZ.]/g,'').slice(0,14);
 container.dataset.reportId=id;container.dataset.reportDate=stamp;host.dataset.reportId=id;host.dataset.reportDate=stamp;
 const header=make('header',undefined,'report-masthead');header.append(make('span','온실지킴  /  OBSERVATION REPORT','report-brand'),make('span',id,'report-id'));
 header.append(block('h1',title,'title'),block('p',subtitle,'subtitle','report-subtitle'));container.append(header);
 const metadata=make('div',undefined,'report-meta');for(const [label,value] of [['문서 번호',id],['작성 시각',stamp],...meta])metadata.append(block('p',label+'  |  '+(value??'미제공'),'meta'));container.append(metadata);
 if(metrics.length){const grid=make('div',undefined,'report-metrics');for(const [label,value] of metrics){const p=block('p',label+'  '+value,'metric');p.append(make('strong',value),make('span',label));p.firstChild.remove();grid.append(p);}container.append(grid);}
 let number=0;
 for(const section of sections){const box=make(section.technical?'details':'section',undefined,'report-section'+(section.tone?' '+section.tone:''));const titleText=(section.technical?'부록':String(++number).padStart(2,'0'))+'. '+section.title;
 box.append(block(section.technical?'summary':'h3',titleText,'heading'));
 for(const text of section.paragraphs??[])box.append(block('p',text,section.technical?'technical':'paragraph'));
 if(section.table){const wrap=make('div',undefined,'report-table-wrap'),table=make('table',undefined,'report-table'),weights=section.table.weights??section.table.columns.map(()=>1),cols=make('colgroup'),total=weights.reduce((a,b)=>a+b,0);for(const weight of weights){const col=make('col');col.style.width=(weight/total*100)+'%';cols.append(col);}table.append(cols);table.dataset.widths=JSON.stringify(weights);const head=make('thead'),body=make('tbody'),tr=make('tr');tr.dataset.reportBlock='tableHead';
 for(const label of section.table.columns)tr.append(make('th',label));head.append(tr);
 for(const row of section.table.rows){const tr=make('tr');tr.dataset.reportBlock='tableRow';for(const value of row)tr.append(make('td',value??'미제공'));body.append(tr);}table.append(head,body);wrap.append(table);box.append(wrap);}
 container.append(box);}
 const foot=make('footer',undefined,'report-signoff');foot.append(block('p','검토 상태  |  자동 생성 · 분석가 확인 전','meta'),block('p','이 문서는 제공된 관측의 분석 기록입니다. 현장 조사·사건 확정·승인을 대신하지 않습니다.','technical'));container.append(foot);
 return {id,issued:stamp};
}
export function frameExistingReport(container,title){
 const sections=[];let current;
 for(const n of [...container.children]){
  if(n.tagName==='SECTION'){sections.push({title:n.querySelector('h3')?.textContent??'관측 내용',paragraphs:[...n.querySelectorAll('p')].map(p=>p.textContent)});continue;}
  if(/^H[23]$/.test(n.tagName)){current={title:n.textContent,paragraphs:[]};sections.push(current);}
  else if(n.tagName==='P'){if(!current){current={title:'분석 개요',paragraphs:[]};sections.push(current);}current.paragraphs.push(n.textContent);}
 }
 return renderReportDocument(container,{title,sections});
}

