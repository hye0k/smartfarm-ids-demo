// Saved-output parity only. No fitting, threshold choice or deployed asset writes.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {inferHIDSBatch} from '../../../../WEB/dist/hids-runtime.js';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(here,'../../../..');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const candidate=read('HIDS/reports/20261213_e1_feature_eda/E1-7f.json');
const parity=read('HIDS/reports/20261213_e1_feature_eda/E1-7f_parity.json');
const observations=parity.test_rows.map((id,i)=>({
 observation_id:String(id),device_id:'saved-public-test',
 hids:Object.fromEntries(Object.entries(parity.raw).map(([k,values])=>[k,values[i]]))
}));
const outputs=inferHIDSBatch(observations,'E1',candidate);
let maxError=0,mismatches=0,tn=0,fp=0,fn=0,tp=0;
outputs.forEach((o,i)=>{
 if(o.status!=='ok')throw Error(`unscored row ${i}: ${o.reason}`);
 maxError=Math.max(maxError,Math.abs(o.attack_score-parity.scores[i]));
 const predicted=o.attack_score>=o.threshold,expected=parity.scores[i]>=parity.threshold;
 mismatches+=Number(predicted!==expected);
 if(Number(parity.labels[i])===1){if(predicted)tp++;else fn++;}
 else {if(predicted)fp++;else tn++;}
});
if(maxError>1e-12||mismatches)throw Error(`parity failed ${maxError} ${mismatches}`);
const result={checked_at:'2026-12-13',rows:outputs.length,max_score_error:maxError,
 verdict_mismatches:mismatches,confusion:{tn,fp,fn,tp},passed:true,
 scope:'Saved 7-feature candidate vs current JS inference implementation; no training, selection, deployment or new generalization test.'};
fs.writeFileSync(path.join(here,'e1_candidate_parity.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result));
