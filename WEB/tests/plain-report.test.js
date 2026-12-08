import assert from 'node:assert/strict';
import {liveReportSections} from '../dist/plain-report.js';
const base={observation:{synthetic:true,device_id:'SF-GW-01',observed_at:'2026-12-01',hids:null,nids:{IN_BYTES:600000,IN_PKTS:10000},target:{attack_fine:'ddos',target_binary:1,label_scope:'synthetic_scenario_assumption'}},records:[{status:'ok',row_id:'example',attack_score:.008081,attack_type:null}],threshold:.496438,display_binding:{device_id:'gateway'}};
const report=liveReportSections(base),text=report.sections.flatMap(s=>s.paragraphs).join('\n');
assert.match(report.verdict,/경보 없음/);assert.ok(!report.verdict.includes('정상'));assert.match(text,/가상으로 작성/);assert.match(text,/0.008081/);assert.match(text,/0.496438/);assert.match(text,/확률로 해석하지/);assert.match(text,/HIDS를 실행하지/);assert.match(text,/경보의 원인이라고 확인한 설명 분석 결과는 아닙니다/);assert.equal(report.sections.find(s=>s.title==='파일의 target과 실제 예측 비교').tone,'warning');assert.ok(report.sections.at(-1).technical);
const attack=liveReportSections({...base,records:[{status:'ok',attack_score:.99,attack_type:'injection'}]});assert.match(attack.sections.flatMap(s=>s.paragraphs).join(' '),/실제 명령·SQL 내용은 읽지/);
const invalid=liveReportSections({...base,records:[{status:'invalid_input',attack_score:null,attack_type:null,reason:'missing'}]});assert.equal(invalid.verdict,'판정 보류');assert.match(invalid.sections.flatMap(s=>s.paragraphs).join(' '),/missing/);
assert.match(liveReportSections({...base,observation:{...base.observation,hids:{cpu:5}}}).sections.flatMap(s=>s.paragraphs).join(' '),/HIDS 실행 모델이 연결되지/);
console.log('PASS readable report, fictional target mismatch, no normal/safety certainty, score semantics, observed-only evidence and missing HIDS');
