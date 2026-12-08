const encoder=new TextEncoder();
// PDF pages contain browser-rendered images, preserving Korean without external fonts/services.
export function imagePagesPDF(images){
 if(!images.length||images.length>50)throw Error('PDF 페이지 수를 확인하세요.');
 const parts=[],offsets=[0];let length=0;
 const put=value=>{const bytes=typeof value==='string'?encoder.encode(value):value;parts.push(bytes);length+=bytes.length;};
 const object=(id,value)=>{offsets[id]=length;put(`${id} 0 obj\n${value}\nendobj\n`);};
 put('%PDF-1.4\n% generated locally\n');object(1,'<< /Type /Catalog /Pages 2 0 R >>');object(2,`<< /Type /Pages /Count ${images.length} /Kids [${images.map((_,i)=>`${3+i*3} 0 R`).join(' ')}] >>`);
 images.forEach((im,i)=>{if(!(im.bytes instanceof Uint8Array)||im.width<1||im.height<1)throw Error('Invalid page image');const id=3+i*3;object(id,`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << /XObject << /PageImage ${id+2} 0 R >> >> /Contents ${id+1} 0 R >>`);const stream='q\n595.28 0 0 841.89 0 0 cm\n/PageImage Do\nQ\n';object(id+1,`<< /Length ${encoder.encode(stream).length} >>\nstream\n${stream}endstream`);offsets[id+2]=length;put(`${id+2} 0 obj\n<< /Type /XObject /Subtype /Image /Width ${im.width} /Height ${im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${im.bytes.length} >>\nstream\n`);put(im.bytes);put('\nendstream\nendobj\n');});
 const start=length,count=3+images.length*3;put(`xref\n0 ${count}\n0000000000 65535 f \n`);for(let i=1;i<count;i++)put(String(offsets[i]).padStart(10,'0')+' 00000 n \n');put(`trailer\n<< /Size ${count} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`);return new Blob(parts,{type:'application/pdf'});
}
export function wrapLine(text,measure,maxWidth){
 const lines=[];let line='';for(const character of text){if(character==='\n'){lines.push(line);line='';continue;}if(line&&measure(line+character)>maxWidth){lines.push(line);line=character;}else line+=character;}if(line)lines.push(line);return lines.length?lines:[''];
}
export function layoutReportBlocks(blocks,measure,{width=794,height=1123,margin=54}={}){
 const bottom=height-68,bodyWidth=width-margin*2,pages=[[]];let y=130,tableHead=null;
 const next=()=>{pages.push([]);y=108;};const push=row=>{pages.at(-1).push({...row,y});y+=row.height;};
 const rowShape=b=>{const weights=b.weights?.length===b.cells.length?b.weights:b.cells.map(()=>1),sum=weights.reduce((a,b)=>a+b,0),widths=weights.map(w=>bodyWidth*w/sum),size=b.kind==='tableHead'?11:10.5;const cells=b.cells.map((text,i)=>({lines:wrapLine(String(text),t=>measure(t,size,b.kind==='tableHead'),widths[i]-14)}));return {...b,size,widths,cells,height:Math.max(...cells.map(c=>c.lines.length))*16+16};};
 const newTablePage=()=>{next();if(tableHead)push(tableHead);};
 for(const b of blocks){
  if(b.kind==='tableHead'){tableHead=rowShape(b);if(y+tableHead.height+48>bottom)next();push(tableHead);continue;}
  if(b.kind==='tableRow'){
   const row=rowShape(b),maxLines=Math.max(...row.cells.map(c=>c.lines.length));let offset=0;
   if(row.height<bottom-108-(tableHead?.height??0)&&y+row.height>bottom)newTablePage();
   while(offset<maxLines){let limit=Math.floor((bottom-y-16)/16);if(limit<1){newTablePage();limit=Math.floor((bottom-y-16)/16);}const take=Math.min(limit,maxLines-offset);
    push({...row,cells:row.cells.map(c=>({lines:c.lines.slice(offset,offset+take)})),height:take*16+16});offset+=take;if(offset<maxLines)newTablePage();}
   y+=0;continue;
  }
  tableHead=null;
  const heading=b.kind==='heading',title=b.kind==='title',small=['meta','technical'].includes(b.kind),size=title?28:heading?18:small?11: b.kind==='metric'?16:14,lineHeight=title?40:heading?30:small?19:24,bold=heading||title||b.kind==='metric';
  if(heading&&y+90>bottom)next();
  for(const text of wrapLine(b.text,t=>measure(t,size,bold),bodyWidth)){if(y+lineHeight>bottom)next();push({kind:b.kind,text,size,bold,height:lineHeight,small});}y+=heading?7:title?12:9;
 }
 if(pages.length>50)throw Error('보고서가 너무 깁니다. 시간 범위를 줄여 주세요.');return pages;
}
export function reportBlocks(content){
 const marked=[...content.querySelectorAll('[data-report-block]')];
 if(marked.length)return marked.map(n=>{
  const kind=n.dataset.reportBlock;
  if(kind==='tableHead'||kind==='tableRow'){let weights;try{weights=JSON.parse(n.closest('table').dataset.widths);}catch{}return {kind,weights,cells:[...n.cells].map(c=>c.textContent.trim())};}
  return {kind,text:kind==='metric'?[n.querySelector('span')?.textContent,n.querySelector('strong')?.textContent].filter(Boolean).join(' : '):n.textContent.trim()};
 }).filter(b=>b.cells||b.text);
 return [...content.querySelectorAll('h2,h3,p,details > summary')].map(n=>({kind:/^(H[23]|SUMMARY)$/.test(n.tagName)?'heading':'paragraph',text:n.textContent.trim()})).filter(b=>b.text);
}
export async function reportPDF(content){
 await document.fonts.ready;const canvas=document.createElement('canvas');canvas.width=1588;canvas.height=2246;const ctx=canvas.getContext('2d');ctx.scale(2,2);
 const width=794,height=1123,margin=54,font='"Malgun Gothic", "Apple SD Gothic Neo", sans-serif';
 const blocks=reportBlocks(content);if(!blocks.length)throw Error('먼저 관측 보고서를 여세요.');if(blocks.length>3000)throw Error('보고서가 너무 큽니다. 시간 범위를 줄여 주세요.');
 const setFont=(size,bold)=>{ctx.font=(bold?'700':'400')+' '+size+'px '+font;};
 const pages=layoutReportBlocks(blocks,(text,size,bold)=>{setFont(size,bold);return ctx.measureText(text).width;}),images=[];
 for(let index=0;index<pages.length;index++){
  ctx.fillStyle='#ffffff';ctx.fillRect(0,0,width,height);ctx.fillStyle='#244b57';ctx.fillRect(margin,65,width-margin*2,3);
  setFont(11,true);ctx.fillText('온실지킴  /  OBSERVATION REPORT',margin,46);setFont(10,false);ctx.textAlign='right';ctx.fillText(content.dataset.reportId??'관측 분석 기록',width-margin,46);ctx.textAlign='left';
  for(const b of pages[index]){
   if(b.cells){let x=margin;const head=b.kind==='tableHead';ctx.fillStyle=head?'#eaf0f3':'#ffffff';ctx.fillRect(margin,b.y,width-margin*2,b.height);ctx.strokeStyle='#cfd9df';ctx.lineWidth=.6;setFont(b.size,head);ctx.fillStyle='#243e49';for(let i=0;i<b.cells.length;i++){ctx.strokeRect(x,b.y,b.widths[i],b.height);b.cells[i].lines.forEach((text,j)=>ctx.fillText(text,x+7,b.y+18+j*16));x+=b.widths[i];}continue;}
   setFont(b.size,b.bold);ctx.fillStyle=b.small?'#5b727d':'#243f4b';
   if(b.kind==='heading'){ctx.fillStyle='#32675c';ctx.fillRect(margin,b.y+3,3,19);ctx.fillStyle='#244b57';}
   if(b.kind==='metric')ctx.fillStyle='#32675c';
   ctx.fillText(b.text,margin+(b.kind==='heading'?10:0),b.y+b.size);
  }
  ctx.strokeStyle='#ccd8de';ctx.beginPath();ctx.moveTo(margin,height-48);ctx.lineTo(width-margin,height-48);ctx.stroke();setFont(10,false);ctx.fillStyle='#647b85';ctx.fillText('관측 분석 기록 · 분석가 확인 전',margin,height-28);ctx.textAlign='right';ctx.fillText((index+1)+' / '+pages.length,width-margin,height-28);ctx.textAlign='left';
  const jpeg=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.94));if(!jpeg)throw Error('PDF 페이지 생성에 실패했습니다.');images.push({width:canvas.width,height:canvas.height,bytes:new Uint8Array(await jpeg.arrayBuffer())});
 }
 canvas.width=1;canvas.height=1;return imagePagesPDF(images);
}
export async function downloadReportPDF(content){const blob=await reportPDF(content),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='스마트팜_관측보고서.pdf';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);}

