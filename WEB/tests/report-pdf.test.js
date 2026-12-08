import assert from 'node:assert/strict';
import {imagePagesPDF,wrapLine,layoutReportBlocks} from '../dist/report-pdf.js';
assert.deepEqual(wrapLine('한글보고서',s=>s.length,3),['한글보','고서']);
assert.deepEqual(wrapLine('abcd\nef',s=>s.length,3),['abc','d','ef']);
assert.deepEqual(wrapLine('a'.repeat(64),s=>s.length,20).map(s=>s.length),[20,20,20,4]);
const blob=imagePagesPDF([{width:1,height:1,bytes:new Uint8Array([255,216,255,217])},{width:1,height:1,bytes:new Uint8Array([255,216,255,217])}]);
assert.equal(blob.type,'application/pdf');const bytes=new Uint8Array(await blob.arrayBuffer()),text=new TextDecoder('latin1').decode(bytes);assert.ok(text.startsWith('%PDF-1.4'));assert.match(text,/\/Count 2/);const xref=Number(/startxref\n(\d+)/.exec(text)[1]);assert.equal(new TextDecoder().decode(bytes.slice(xref,xref+4)),'xref');
const entries=text.slice(text.indexOf('xref\n')).split('\n').slice(3,11);for(let i=0;i<entries.length;i++){const offset=Number(entries[i].slice(0,10));assert.equal(new TextDecoder().decode(bytes.slice(offset,offset+String(i+1).length+6)),`${i+1} 0 obj`);}
assert.throws(()=>imagePagesPDF([]));
const table=[{kind:'heading',text:'관측별 결과'},{kind:'tableHead',cells:['관측','판정'],weights:[2,1]},...Array.from({length:100},(_,i)=>({kind:'tableRow',cells:['관측 '+i,'경보 없음'],weights:[2,1]}))];
const pages=layoutReportBlocks(table,(s,size)=>s.length*size*.6);
assert.ok(pages.length>1);assert.equal(pages.flat().filter(b=>b.kind==='tableRow').length,100);
for(const page of pages.slice(1))assert.equal(page[0].kind,'tableHead','repeat the table header after each page break');
for(const page of pages)for(const b of page)assert.ok(b.y+b.height<=1123-68,'content stays above footer');
const long=layoutReportBlocks([{kind:'tableHead',cells:['원본 기록']},{kind:'tableRow',cells:['x'.repeat(12000)]}],(s,size)=>s.length*size*.6);
assert.equal(long.flat().filter(b=>b.kind==='tableRow').map(b=>b.cells[0].lines.join('')).join(''),'x'.repeat(12000),'long rows paginate without dropping content');
console.log('PASS CJK/hash line wrapping, multi-page PDF structure and binary cross-reference offsets');
