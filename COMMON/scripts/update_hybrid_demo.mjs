import fs from 'node:fs';
import {inferHIDSBatch} from '../../WEB/dist/hids-runtime.js';
const root=new URL('../../',import.meta.url),read=p=>JSON.parse(fs.readFileSync(new URL(p,root)));
const art=read('WEB/dist/hids-models/E2-hybrid.json'),data=read('WEB/dist/record-examples/demo-logs.json'),rows=data.observations.filter(o=>o.equipment);
function prediction(r,v){let x=r.inputs.map(k=>v[k]);if(r.kind==='poly2'){const[a,b]=x;x=[a,b,a*b,a*a,b*b];}return [1,...x].reduce((s,a,i)=>s+(a-r.mu[i])/r.sd[i]*r.w[i],0)+r.center;}
function consistent(){const v={WaterLevel:20,Temperature:26,Humidity:65,SoilHumidity2:34,LightIntensity:1000,AirQuality:400,WaterPumpToTank:'Inactive',WaterPumpFromTank:'Inactive',Light:'On'};
 for(const target of ['Ec','Tds','SoilHumidity1','WaterTemperature','HeatIndex']){const r=art.relations.relations.find(r=>r.target===target);v[target]=prediction(r,v);}return v;}
let chosen;
for(const pump of ['Inactive','Active'])for(const light of ['On','Off']){
 const raw={...consistent(),WaterPumpToTank:pump,Light:light};const obs=Array.from({length:31},()=>({...rows[0],equipment:raw}));
 const output=inferHIDSBatch(obs,'E2',art).at(-1);if(!chosen&&output.status==='ok'&&output.attack_score<.5)chosen=raw;
}
if(!chosen)throw Error('No consistent fictional clear example; do not change model');
rows.forEach((o,i)=>{o.equipment={...chosen};if(i>=40)o.equipment.HeatIndex+=2;o.scenario_note=i<40?'가상 정상 관계를 유지한 설비 입력':'가상 열지수 관계 위반 입력 (고장·공격 원인 미확정)';});
data.description='Authored fictional inputs selected to demonstrate fixed NIDS/E1 and exploratory HYBRID-PR alert, clear and hold states; not evaluation data.';
data.demo_selection='Fixed model verdicts inspected for UI coverage; no scores or truth labels in inputs. Equipment values illustrate learned relation consistency and violation, not a validated attack.';
const output=inferHIDSBatch(data.observations,'E2',art).filter((_,i)=>data.observations[i].equipment);const counts={alert:0,clear:0,held:0};for(const r of output)counts[r.status!=='ok'?'held':r.attack_score>=r.threshold?'alert':'clear']++;
if(!counts.alert||!counts.clear||!counts.held)throw Error(JSON.stringify(counts));
fs.writeFileSync(new URL('WEB/dist/record-examples/demo-logs.json',root),JSON.stringify(data,null,2)+'\n');
fs.writeFileSync(new URL('WEB/reports/demo_state_coverage/hybrid_verification.json',root),JSON.stringify({scope:'fictional UI selection only, not performance evaluation',equipment_counts:counts,models_changed:'E2 switched to saved exploratory HYBRID-PR; no fitting',embedded_predictions:false},null,2));console.log(counts);
