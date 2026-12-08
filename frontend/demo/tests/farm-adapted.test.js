import assert from 'node:assert/strict';
import fs from 'node:fs';
import crypto from 'node:crypto';
import {BrowserNIDS} from '../dist/nids-runtime.js';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const manifest=read('../dist/model/manifest.json');
assert.equal(manifest.binary_source,'NF_then_Farm43');
const bytes=fs.readFileSync(new URL('../dist/'+manifest.artifact,import.meta.url));
assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),manifest.artifact_sha256);
const runtime=new BrowserNIDS(JSON.parse(bytes));
assert.equal(runtime.threshold,0.8190640807151794);
assert.equal(runtime.model.a_binary.trees.length,800);
assert.match(runtime.model.type_validation,/not validated/);
let maxError=0;
for(const v of read('../../../reports/nids/farm_adapted/runtime_parity_vectors.json')){
 const now=runtime.predict(v.inputs,v.profile),expected=v.expected;
 assert.equal(now.status,expected.status);maxError=Math.max(maxError,Math.abs(now.attack_score-expected.attack_score));
 assert.ok(Math.abs(now.attack_score-expected.attack_score)<1e-6);
 assert.equal(now.attack_score>=runtime.threshold,expected.attack_score>=runtime.threshold);
 assert.equal(now.attack_type,expected.attack_type);
}
const missing=runtime.predict({PROTOCOL:6},'farm');assert.equal(missing.status,'invalid_input');assert.equal(missing.attack_score,null);
console.log('PASS adapted800-tree model, locked threshold, hash, Python/JS scores/verdicts/type parity; max error',maxError);
