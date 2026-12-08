import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parseObservationFile,observationRow} from '../dist/single-observation.js';
import {BrowserNIDS} from '../dist/nids-runtime.js';
const folder=new URL('../dist/observation-samples/',import.meta.url),catalog=JSON.parse(readFileSync(new URL('catalog.json',folder)));
const runtime=new BrowserNIDS(JSON.parse(readFileSync(new URL('../dist/model/frozen-nids.json',import.meta.url))));
assert.equal(catalog.length,10);assert.equal(new Set(catalog.map(x=>x.file)).size,10);
for(const entry of catalog){const text=readFileSync(new URL(entry.file,folder),'utf8'),obs=parseObservationFile(text);assert.equal(obs.synthetic,true);assert.equal(obs.hids,null);assert.equal(obs.target.empirically_verified,false);const result=runtime.predict(observationRow(obs),obs.profile);assert.equal(result.status,'ok');assert.deepEqual(result,runtime.predict(observationRow({...obs,target:{attack_fine:'changed'}}),obs.profile));}
assert.throws(()=>parseObservationFile('not JSON'),/JSON/);
assert.throws(()=>parseObservationFile('[]'),/한 건/);
assert.throws(()=>parseObservationFile(' '.repeat(1024*1024+1)),/1MB/);
console.log('PASS ten uploadable single-observation JSONs, frozen inference, target exclusion and malformed/array/oversize rejection');
