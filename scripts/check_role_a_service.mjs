// Verify the actual A-only asset and refresh replay outputs, never input selection.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {BrowserNIDS} from '../frontend/demo/dist/nids-runtime.js';
import {parseRecordFile,summarizeRecords} from '../frontend/demo/dist/record-analysis.js';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const model=read('../frontend/demo/dist/model/frozen-nids.json');
assert.equal(model.binary_source,'A');assert.equal(model.type_source,'A');
for(const key of ['b_pre','b_layers','type_weights'])assert.equal(Object.hasOwn(model,key),false);
const runtime=new BrowserNIDS(model);
const manifest=read('../frontend/demo/dist/model/a-reference-manifest.json');
const observations=parseRecordFile(readFileSync(new URL('../frontend/demo/dist/record-examples/farm100.json',import.meta.url),'utf8'),'farm100.json');
const records=observations.map(observation=>({observation,filename:'farm100.json',
 contract_version:'nids-browser-run-v1',execution_mode:'browser_live_inference',
 model_artifact_sha256:manifest.artifact_sha256,python_system_sha256:manifest.python_system_sha256,
 threshold:runtime.threshold,profile:observation.profile,
 records:[runtime.predict(observation.nids,observation.profile)]}));
const previous=read('../reports/research/b_ensemble_before_a_only_20261204/farm100-results.json');
let typeChanges=0;
for(let i=0;i<records.length;i++){
 const before=previous.records[i].records[0],now=records[i].records[0];
 assert.equal(records[i].observation.observation_id,previous.records[i].observation.observation_id);
 assert.equal(now.attack_score,before.attack_score,'Binary A score must stay unchanged');
 assert.equal(now.status,before.status);typeChanges+=Number(now.attack_type!==before.attack_type);
}
const result={purpose:'UI replay and unchanged-A migration QA, not new performance or tuning',
 summary:summarizeRecords(records),model_policy:'binary A; type A; B research-only',records};
writeFileSync(new URL('../frontend/demo/dist/record-examples/farm100-results.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
const report={B_in_browser_asset:false,A_binary_unchanged_on_farm100:true,records:100,type_changes_vs_old_ensemble:typeChanges,
 summary:result.summary,parity:read('../../output/browser_nids_qa/role_a_parity_result.json'),model:manifest};
mkdirSync(new URL('../reports/role_a/20261204_a_only/',import.meta.url),{recursive:true});
writeFileSync(new URL('../reports/role_a/20261204_a_only/verification.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({...report,model:undefined}));
