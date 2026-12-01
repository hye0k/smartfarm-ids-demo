import assert from 'node:assert/strict';
import {imagePagesPDF,wrapLine} from '../dist/report-pdf.js';
assert.deepEqual(wrapLine('한글보고서',s=>s.length,3),['한글보','고서']);
assert.deepEqual(wrapLine('abcd\nef',s=>s.length,3),['abc','d','ef']);
assert.deepEqual(wrapLine('a'.repeat(64),s=>s.length,20).map(s=>s.length),[20,20,20,4]);
const blob=imagePagesPDF([{width:1,height:1,bytes:new Uint8Array([255,216,255,217])},{width:1,height:1,bytes:new Uint8Array([255,216,255,217])}]);
assert.equal(blob.type,'application/pdf');const bytes=new Uint8Array(await blob.arrayBuffer()),text=new TextDecoder('latin1').decode(bytes);assert.ok(text.startsWith('%PDF-1.4'));assert.match(text,/\/Count 2/);const xref=Number(/startxref\n(\d+)/.exec(text)[1]);assert.equal(new TextDecoder().decode(bytes.slice(xref,xref+4)),'xref');
const entries=text.slice(text.indexOf('xref\n')).split('\n').slice(3,11);for(let i=0;i<entries.length;i++){const offset=Number(entries[i].slice(0,10));assert.equal(new TextDecoder().decode(bytes.slice(offset,offset+String(i+1).length+6)),`${i+1} 0 obj`);}
assert.throws(()=>imagePagesPDF([]));
console.log('PASS CJK/hash line wrapping, multi-page PDF structure and binary cross-reference offsets');
