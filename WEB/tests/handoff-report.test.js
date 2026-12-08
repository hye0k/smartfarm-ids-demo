import assert from 'node:assert/strict';
import fs from 'node:fs';
import {validateParallelReport,parallelReportSections} from '../dist/parallel-result.js';
for(const name of ['different_verdicts','hids_held','hids_missing','hids_error']){
 const value=JSON.parse(fs.readFileSync(new URL('../dist/handoff-examples/'+name+'.json',import.meta.url),'utf8'));
 validateParallelReport(value);
 assert.equal(value.demo_only,true);
 const sections=parallelReportSections(value),text=sections.flatMap(s=>s.paragraphs).join('\n');
 assert.match(text,/연결 점검용 가상/);
 assert.match(text,/가중 최종 판정을 만들지/);
 assert.equal(sections.filter(s=>s.title.endsWith('개별 결과')).length,2);
 if(name==='different_verdicts'){assert.match(text,/공격 의심/);assert.match(text,/현재 공격 경보 없음/);}
 if(name==='hids_held'){assert.match(text,/invalid_input/);assert.match(text,/점수 없음/);}
 if(['hids_missing','hids_error'].includes(name))assert.match(text,/결과가 없으므로 정상/);
 assert.equal(value.channels[0].observations[0].attack_score,.8);
}
console.log('PASS four explicit mock handoffs, separate verdicts, missing/error/held, dialog/PDF text');
