import assert from 'node:assert/strict';
import {BrowserNIDS,parseCSV} from '../dist/nids-runtime.js';
assert.equal(parseCSV('\uFEFFa,b\r\n"x,y",1\r\n')[0].a,'x,y');
assert.throws(()=>parseCSV('a,a\n1,2'),/중복/);
assert.throws(()=>parseCSV('a,b\n1'),/컬럼 수/);
assert.throws(()=>parseCSV('a\n"unterminated'),/닫히지/);
assert.throws(()=>parseCSV('a\n1\n2',1),/최대/);
const model={version:'browser-nids-a-v1',binary_source:'A',type_source:'A',features:Array.from({length:13},(_,i)=>'f'+i)};
const runtime=new BrowserNIDS(model);assert.throws(()=>runtime.predictRows([{label:1}],'nf'),/필수/);
assert.equal(runtime.predict({},'nf').status,'invalid_input');
console.log('PASS CSV structure, limits, missing inputs and fail-closed validation');

assert.throws(()=>new BrowserNIDS({...model,b_layers:[]}),/지원하지/);
