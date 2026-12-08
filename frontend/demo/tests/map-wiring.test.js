import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {wirePaths} from '../dist/map-wiring.js';
const p={temperature:{x:128,y:200},humidity:{x:128,y:400},irrigation:{x:370,y:200},ventilation:{x:370,y:400},switch:{x:560,y:280},gateway:{x:825,y:280},server:{x:1170,y:280},nids:{x:560,y:496},hids:{x:1040,y:470},analysis:{x:1142,y:565},external:{x:825,y:94}};
const d=wirePaths(p);assert.match(d['edge-temperature'],/^M128 200H249V280H560$/);assert.equal(d['edge-nids'],'M560 280V496H560');assert.equal(d['edge-nids-analysis'],'M560 496V565H1142');assert.equal(d['edge-hids-analysis'],'M1040 470V565H1142');assert.throws(()=>wirePaths({}));
const html=readFileSync(new URL('../dist/index.html',import.meta.url),'utf8');assert.ok(html.indexOf('<section id="live-analysis"')<html.indexOf('<section class="farm-panel"'));assert.ok(html.includes('id="observation-file"'));assert.ok(!html.includes('id="single-fields"'));assert.ok(!html.includes('id="live-file"'));
console.log('PASS continuous icon anchors, separate analysis routes, direct/sample controls and input-before-map layout');

for(const key of ["temperature","humidity","irrigation","ventilation","gateway","server"]){assert.ok(d["edge-hids-"+key],key+" host route missing");assert.ok(html.includes(`id="edge-hids-${key}"`));}
assert.ok(html.includes("E1·E2 고정 모델을 실제 실행"));
assert.ok(html.includes("실시간 수집은 연결 전"));
