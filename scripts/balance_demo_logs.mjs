import fs from 'node:fs';
import {BrowserNIDS} from '../frontend/demo/dist/nids-runtime.js';
import {observationRow} from '../frontend/demo/dist/single-observation.js';
import {inferHIDSBatch} from '../frontend/demo/dist/hids-runtime.js';
const base=new URL('../frontend/demo/dist/',import.meta.url),path=new URL('record-examples/demo-logs.json',base);
const data=JSON.parse(fs.readFileSync(path,'utf8'));
const activeManifest=JSON.parse(fs.readFileSync(new URL('model/manifest.json',base),'utf8'));
const nids=new BrowserNIDS(JSON.parse(fs.readFileSync(new URL(activeManifest.artifact,base),'utf8')));
const host=JSON.parse(fs.readFileSync(new URL('hids-models/E1.json',base),'utf8'));
const equipment=JSON.parse(fs.readFileSync(new URL('hids-models/E2.json',base),'utf8'));
const state=(r,t)=>r.status!=='ok'?'held':r.attack_score>=t?'alert':'clear';
let seed=20261208;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
const pick=a=>a[Math.floor(random()*a.length)];
const examples=JSON.parse(fs.readFileSync(new URL('record-examples/observations.json',base),'utf8')).observations;
const buckets={alert:[],clear:[]};
for(const o of examples){const r=nids.predict(observationRow(o),o.profile);if(r.status==='ok')buckets[state(r,nids.threshold)].push(o.nids);}
if(!buckets.alert.length||!buckets.clear.length)throw Error('NIDS fictional templates must cover both real verdicts');
const nrows=data.observations.filter(o=>o.nids);
nrows.forEach((o,i)=>{o.nids=structuredClone(buckets[i<8?'clear':'alert'][i% buckets[i<8?'clear':'alert'].length]);if(i>=16){delete o.nids.IN_BYTES;o.scenario_note='가상 수집 오류: 필수 바이트 기록 누락';}else o.scenario_note='가상 통신 관측: 세 상태 시연을 위해 선택한 입력';});
const hrows=data.observations.filter(o=>o.hids),hb={alert:[],clear:[]};
for(let i=0;i<10000&&(hb.alert.length<8||hb.clear.length<8);i++){
 const raw={TRUN:pick([0,0,0,1,2]),TSLPI:pick([0,1,2,4,8,16,30,60]),TSLPU:0,POLI:'norm',NICE:pick([0,0,19]),PRI:pick([100,120,139]),RTPR:0,CPUNR:pick([0,1,2,3]),Status:pick(['0','N','NE','NS']),EXC:0,State:pick(['S','R','I','Z']),CPU:pick([0,0,.01,.02,.05,.1,.2,.5,1,3])};
 const o={...hrows[0],hids:raw},r=inferHIDSBatch([o],'E1',host)[0],s=state(r,host.policy.threshold);
 if(hb[s]?.length<8)hb[s].push(raw);
}
if(hb.alert.length<8||hb.clear.length<8)throw Error('Host fictional candidates do not cover both fixed-model verdicts');
hrows.forEach((o,i)=>{o.hids=structuredClone(hb[i<8?'clear':'alert'][i%8]);if(i>=16){delete o.hids.CPU;o.scenario_note='가상 수집 오류: 프로세스 CPU 지표 누락';}else o.scenario_note='가상 프로세스 관측: 세 상태 시연을 위해 선택한 입력';});
data.description='Authored fictional inputs intentionally selected for UI state coverage with fixed models. Not an evaluation sample; no truth labels or predictions embedded.';
data.demo_selection='Fixed-model verdicts were inspected to choose demonstration inputs. Counts are deliberately unrepresentative of performance.';
fs.writeFileSync(path,JSON.stringify(data,null,2)+'\n');
const counts={};
for(const [key,ch,art] of [['nids','NIDS',null],['hids','E1',host],['equipment','E2',equipment]]){
 const rows=data.observations.filter(o=>o[key]!=null);
 const predictions=key==='nids'?rows.map(o=>nids.predict(observationRow(o),o.profile)):inferHIDSBatch(rows,ch,art);
 counts[ch]={alert:0,clear:0,held:0};for(const r of predictions)counts[ch][state(r,key==='nids'?nids.threshold:art.policy.threshold)]++;
 if(Object.values(counts[ch]).some(n=>n===0))throw Error(ch+' missing a demonstration state');
}
const report={scope:'deliberately selected fictional UI coverage; not empirical evaluation',models_changed:false,embedded_predictions:false,counts};
fs.mkdirSync(new URL('../reports/web/demo_state_coverage/',import.meta.url),{recursive:true});
fs.writeFileSync(new URL('../reports/web/demo_state_coverage/verification.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log(counts);
