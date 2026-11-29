import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { campaign } from '../src/spiral_ln/ldt_comp_02_10.mjs';
import { extension } from '../src/spiral_ln/ldt_comp_adaptive_extension.mjs';

function normalize(value){
  if(typeof value==="number"){if(!Number.isSafeInteger(value))throw Error("use exact rational strings");return String(value)}
  if(typeof value==="string"&&/^-?\d+(\/-?\d+)?$/.test(value)){
    let [n,d="1"]=value.split("/").map(BigInt);if(typeof d==="string")d=BigInt(d);
    if(!d)throw Error("zero denominator");if(d<0n){n=-n;d=-d}
    let a=n<0n?-n:n,b=d;while(b){[a,b]=[b,a%b]}n/=a;d/=a;return d===1n?String(n):n+"/"+d
  }
  if(Array.isArray(value))return value.map(normalize);
  if(value!==null&&typeof value==="object")return Object.fromEntries(Object.keys(value).sort().map(k=>[k,normalize(value[k])]));
  if(value===undefined)throw Error("missing answer");return value
}

function score(packets,responses){
  const by=new Map(),gold=new Map(packets.map(p=>[p.gold.id,p]));
  for(const row of responses){if(!gold.has(row.id)||by.has(row.id))throw Error("unknown or duplicate response id: "+row.id);by.set(row.id,row)}
  const results={},details=[];
  for(const p of packets){const id=p.gold.id,r=by.get(id),f=p.public.family,m=results[f]??={n:0,correct:0,explanation_present:0,submitted:0};m.n++;let correct=false;
    if(r){m.submitted++;try{correct=JSON.stringify(normalize(r.answer))===JSON.stringify(normalize(p.gold.answer))}catch(e){correct=false}
      if(typeof r.explanation==="string"&&r.explanation.trim())m.explanation_present++}
    m.correct+=Number(correct);details.push({id,family:f,submitted:!!r,correct})}
  const total=Object.values(results).reduce((a,v)=>({n:a.n+v.n,correct:a.correct+v.correct,submitted:a.submitted+v.submitted,explanation_present:a.explanation_present+v.explanation_present}),{n:0,correct:0,submitted:0,explanation_present:0});
  return {total,by_family:results,details,explanation_semantics_scored:false}
}

const root=fileURLToPath(new URL('../',import.meta.url));
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
function blob(path){const bytes=readFileSync(resolve(root,path));return createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex')}
const files=[
  ['src/spiral_ln/ldt_comp_02_10.mjs','output/evaluation_ldt/ldt_comp_02_10.json'],
  ['src/spiral_ln/ldt_comp_adaptive_extension.mjs','output/evaluation_ldt/ldt_comp_adaptive_extension.json']
];
const jsonl=rows=>rows.map(r=>JSON.stringify(r)).join('\n')+'\n';
const [mode='verify',arg,filename]=process.argv.slice(2);
const c=campaign();
if(mode==='verify'){
  const results=[c.receipt,extension()];
  for(let i=0;i<files.length;i++){const [src,receipt]=files[i],expected=JSON.parse(readFileSync(resolve(root,receipt),'utf8'));assert.deepEqual({...results[i],source_blob_sha:blob(src)},expected)}
  for(const split of Object.values(c.packets)){
    assert.equal(score(split,split.map(p=>p.gold)).total.correct,split.length);
    assert.equal(score(split,[]).total.correct,0);
  }
  const p=c.packets.train[0];assert.throws(()=>score([p],[p.gold,p.gold]));
  console.log(JSON.stringify({verified:true,splitCounts:c.receipt.splitCounts}));
}else if(mode==='generate'){
  if(!arg)throw Error('generate requires an output directory');
  const out=resolve(arg),pub=resolve(out,'public'),ev=resolve(out,'evaluator-only');mkdirSync(pub,{recursive:true});mkdirSync(ev,{recursive:true});
  const manifest={campaign:c.receipt.campaign,source_blob_sha:blob(files[0][0]),files:{}};
  for(const [split,rows] of Object.entries(c.packets)){
    for(const [dir,key] of [[pub,'public'],[ev,'gold']]){
      const path=resolve(dir,split+'.jsonl'),bytes=jsonl(rows.map(p=>p[key]));writeFileSync(path,bytes);
      manifest.files[(key==='public'?'public':'evaluator-only')+'/'+split+'.jsonl']={sha256:digest(bytes),rows:rows.length};
    }
  }
  writeFileSync(resolve(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');console.log(JSON.stringify(manifest));
}else if(mode==='score'){
  if(!c.packets[arg]||!filename)throw Error('score requires train|dev|heldout and responses.jsonl');
  const responses=readFileSync(filename,'utf8').split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);
  console.log(JSON.stringify(score(c.packets[arg],responses),null,2));
}else throw Error('use verify | generate DIR | score SPLIT RESPONSES.jsonl');
