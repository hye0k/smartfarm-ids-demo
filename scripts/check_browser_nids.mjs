import {readFileSync,writeFileSync} from 'node:fs';
import {BrowserNIDS} from '../frontend/demo/dist/nids-runtime.js';
const model=JSON.parse(readFileSync(new URL('../frontend/demo/dist/model/frozen-nids.json',import.meta.url)));
const vectors=JSON.parse(readFileSync(process.argv[2],'utf8'));const runtime=new BrowserNIDS(model);
let maxError=0,typeMismatches=0,verdictMismatches=0,statusMismatches=0;
for(const v of vectors){const got=runtime.predict(v.inputs,v.profile),want=v.expected;
 if(got.status!==want.status)statusMismatches++;
 if(got.status==='ok'&&want.status==='ok'){
  maxError=Math.max(maxError,Math.abs(got.attack_score-want.attack_score));
  if(got.attack_type!==want.attack_type)typeMismatches++;
  if((got.attack_score>=runtime.threshold)!==(want.attack_score>=runtime.threshold))verdictMismatches++;
 }
}
const first=vectors.find(v=>v.expected.status==='ok');
const before=runtime.predict(first.inputs,first.profile),after=runtime.predict({...first.inputs,label:'ransomware',attack_type:'ddos',target_binary:0},first.profile);
if(JSON.stringify(before)!==JSON.stringify(after))throw Error('Labels changed model input');
for(const invalid of [{...first.inputs,IN_BYTES:''},{...first.inputs,IN_PKTS:-1},{...first.inputs,TCP_FLAGS:512},{...first.inputs,PROTOCOL:255}]){
 if(runtime.predict(invalid,'farm').status!=='invalid_input')throw Error('Invalid measurement accepted');
}
const low=runtime.predict({...first.inputs,TCP_FLAGS:2},'farm'),high=runtime.predict({...first.inputs,TCP_FLAGS:258},'farm');
if(low.attack_score!==high.attack_score||low.attack_type!==high.attack_type)throw Error('Farm NS-bit mapping mismatch');
const result={rows:vectors.length,max_score_error:maxError,type_mismatches:typeMismatches,verdict_mismatches:verdictMismatches,status_mismatches:statusMismatches};
if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(result,null,2));console.log(JSON.stringify(result));
if(maxError>1e-5||typeMismatches||verdictMismatches||statusMismatches)process.exitCode=1;
