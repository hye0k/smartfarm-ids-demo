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
export async function reportPDF(content){
 await document.fonts.ready;const canvas=document.createElement('canvas');canvas.width=1588;canvas.height=2246;const ctx=canvas.getContext('2d');ctx.scale(2,2);
 const width=794,height=1123,margin=54,bodyWidth=width-margin*2,font='"Malgun Gothic", "Apple SD Gothic Neo", sans-serif';
 const blocks=[...content.querySelectorAll('h2,h3,p,details > summary')].map(n=>({text:n.textContent.trim(),heading:/^(H[23]|SUMMARY)$/.test(n.tagName)})).filter(b=>b.text);
 if(!blocks.length)throw Error('먼저 관측 보고서를 여세요.');if(blocks.length>2000)throw Error('보고서가 너무 큽니다. 인쇄 기능을 이용하세요.');
 const pages=[[]];let y=146;
 for(const block of blocks){if(block.heading&&y+100>height-70){pages.push([]);y=115;}const technical=/^(모델:|입력:)/.test(block.text),size=block.heading?21:technical?12:16,lineHeight=block.heading?32:technical?20:27;ctx.font=`${block.heading?'700':'400'} ${size}px ${font}`;const lines=wrapLine(block.text,t=>ctx.measureText(t).width,bodyWidth);for(const line of lines){if(y+lineHeight>height-70){pages.push([]);y=115;}pages.at(-1).push({text:line,y,size,bold:block.heading,technical});y+=lineHeight;}y+=block.heading?8:15;}
 if(pages.length>50)throw Error('보고서가 너무 깁니다. 인쇄 기능을 이용하세요.');const images=[];
 for(let index=0;index<pages.length;index++){
  ctx.fillStyle='#ffffff';ctx.fillRect(0,0,width,height);ctx.fillStyle='#1d6b50';ctx.fillRect(0,0,width,10);ctx.font=`700 12px ${font}`;ctx.fillText('SMART FARM · OBSERVATION REPORT',margin,43);ctx.font=`700 ${index===0?29:20}px ${font}`;ctx.fillText(index===0?'스마트팜 관측 보고서':'관측 보고서 · 계속',margin,index===0?92:81);
  for(const line of pages[index]){ctx.font=`${line.bold?'700':'400'} ${line.size}px ${font}`;ctx.fillStyle=line.technical?'#526b61':'#193e32';ctx.fillText(line.text,margin,line.y);}
  ctx.strokeStyle='#dce8e1';ctx.beginPath();ctx.moveTo(margin,height-48);ctx.lineTo(width-margin,height-48);ctx.stroke();ctx.font=`400 11px ${font}`;ctx.fillStyle='#607568';ctx.fillText('온실지킴 · 개별 관측 결과',margin,height-27);ctx.textAlign='right';ctx.fillText(`${index+1} / ${pages.length}`,width-margin,height-27);ctx.textAlign='left';
  const jpeg=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.94));if(!jpeg)throw Error('PDF 페이지 생성에 실패했습니다.');images.push({width:canvas.width,height:canvas.height,bytes:new Uint8Array(await jpeg.arrayBuffer())});
 }
 canvas.width=1;canvas.height=1;return imagePagesPDF(images);
}
export async function downloadReportPDF(content){const blob=await reportPDF(content),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='스마트팜_관측보고서.pdf';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);}
