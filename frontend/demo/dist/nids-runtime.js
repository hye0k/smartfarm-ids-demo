// Inference only: frozen A trees + B MLP, with the original preprocessing and policy.
const f=Math.fround;
export function parseCSV(text,maxRows=1000){
 if(typeof text!=='string'||text.length>2*1024*1024)throw Error('2MB 이하 CSV를 사용하세요.');
 text=text.replace(/^\uFEFF/,'');let rows=[],row=[],cell='',quoted=false,closed=false;
 const finish=()=>{row.push(cell);if(row.some(v=>v.trim()!==''))rows.push(row);row=[];cell='';closed=false;if(rows.length>maxRows+1)throw Error(`최대 ${maxRows}행까지 분석합니다.`);};
 for(let i=0;i<text.length;i++){
  const c=text[i];
  if(quoted){if(c==='"'){if(text[i+1]==='"'){cell+='"';i++;}else{quoted=false;closed=true;}}else cell+=c;continue;}
  if(c==='"'){if(cell||closed)throw Error('CSV 따옴표 형식을 확인하세요.');quoted=true;}
  else if(c===','){row.push(cell);cell='';closed=false;}
  else if(c==='\n'||c==='\r'){if(c==='\r'&&text[i+1]==='\n')i++;finish();}
  else{if(closed)throw Error('CSV 따옴표 뒤에는 구분자가 필요합니다.');cell+=c;}
 }
 if(quoted)throw Error('닫히지 않은 CSV 따옴표가 있습니다.');if(cell||row.length)finish();
 if(rows.length<2)throw Error('헤더와 입력 행이 필요합니다.');const header=rows.shift().map(v=>v.trim());
 if(header.some(v=>!v)||new Set(header).size!==header.length)throw Error('비어 있거나 중복된 컬럼 이름이 있습니다.');
 return rows.map((r,i)=>{if(r.length!==header.length)throw Error(`${i+2}행의 컬럼 수가 다릅니다.`);return Object.fromEntries(header.map((key,j)=>[key,r[j]]));});
}
const protocolNames={tcp:6,udp:17,icmp:1,igmp:2,icmpv6:58};
function numeric(v){if(typeof v==='boolean'||v===null||v===undefined||!/^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?$/i.test(String(v).trim()))return NaN;return Number(v);}
function softmax(x){const max=Math.max(...x),v=x.map(n=>Math.exp(n-max)),sum=v.reduce((a,b)=>a+b,0);return v.map(n=>n/sum);}
function treesPredict(model,x){
 const base=model.base.map(f),logistic=model.objective==='binary:logistic';
 const margins=logistic?[f(Math.log(base[0]/(1-base[0])))]:base.slice();
 x=x.map(f);
 model.trees.forEach((tree,i)=>{let node=0;while(tree.left_children[node]!==-1){const v=x[tree.split_indices[node]];node=Number.isNaN(v)?(tree.default_left[node]?tree.left_children[node]:tree.right_children[node]):v<f(tree.split_conditions[node])?tree.left_children[node]:tree.right_children[node];}const group=model.groups[i];margins[group]=f(margins[group]+f(tree.split_conditions[node]));});
 return logistic?[f(1/(1+Math.exp(-margins[0])))]:softmax(margins).map(f);
}
export class BrowserNIDS{
 constructor(model){
  if(model.version!=='browser-nids-v1'||model.binary_source!=='A'||model.type_weights.A!==.8||model.type_weights.B!==.2||model.features.length!==13||model.b_layers.length!==3)throw Error('지원하지 않는 모델입니다.');
  this.model=model;this.features=model.features;this.threshold=model.threshold;
 }
 prepare(row,profile){
  if(!['nf','farm'].includes(profile))throw Error('입력 출처를 선택하세요.');const x={};
  for(const key of this.features){let value=key==='PROTOCOL'&&typeof row[key]==='string'&&row[key].trim().toLowerCase() in protocolNames?protocolNames[row[key].trim().toLowerCase()]:numeric(row[key]);if(!Number.isFinite(value)||value<0)throw Error(`${key}: 누락·음수·비수치 값`);x[key]=value;}
  if(!Number.isInteger(x.PROTOCOL)||!this.model.a_pre.binary[0].categories.includes(String(x.PROTOCOL)))throw Error('지원하지 않는 PROTOCOL 값');
  const converted=[];for(const key of ['TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS']){const value=x[key];if(!Number.isInteger(value)||value>(profile==='farm'?511:255))throw Error(`${key}: 플래그 범위 오류`);if(profile==='farm'&&value>255){x[key]=value&255;converted.push(key);}}
  x.PROTOCOL=String(x.PROTOCOL);return {x,converted};
 }
 aTransform(x,kind){return this.model.a_pre[kind].flatMap(block=>block.kind==='onehot'?block.categories.map(c=>Number(x[block.columns[0]]===c)):block.columns.map(c=>x[c]));}
 bPredict(x){
  const p=this.model.b_pre;let v=['logs','plain'].flatMap(key=>p[key].columns.map((name,i)=>f(((key==='logs'?Math.log1p(x[name]):x[name])-p[key].mean[i])/p[key].scale[i])));
  v.push(...p.categories.categories[0].map(c=>Number(x.PROTOCOL===c)));
  this.model.b_layers.forEach((layer,index)=>{v=layer.weight.map((weights,i)=>{let sum=0;for(let j=0;j<v.length;j++)sum=f(sum+f(weights[j]*v[j]));sum=f(sum+layer.bias[i]);return index<2?Math.max(0,sum):sum;});});return softmax(v);
 }
 predict(row,profile='nf'){
  try{
   const {x,converted}=this.prepare(row,profile),score=treesPredict(this.model.a_binary,this.aTransform(x,'binary'))[0];let type=null;
   if(score>=this.threshold){const a=treesPredict(this.model.a_type,this.aTransform(x,'type')),b=this.bPredict(x),q=this.model.a_order.map((ai,i)=>.8*a[ai]+.2*b[i]);type=this.model.classes[q.indexOf(Math.max(...q))];}
   return {status:'ok',attack_score:score,attack_type:type,converted_flags:converted};
  }catch(error){return {status:'invalid_input',attack_score:null,attack_type:null,reason:error.message,converted_flags:[]};}
 }
 predictRows(rows,profile){
  if(!rows.length||rows.length>1000)throw Error('1~1000행을 입력하세요.');const missing=this.features.filter(k=>!Object.hasOwn(rows[0],k));if(missing.length)throw Error('필수 컬럼 누락: '+missing.join(', '));
  return rows.map((row,i)=>({input_row:i+2,row_id:String(row.row_id||`upload:${i+1}`),...this.predict(row,profile)}));
 }
}
