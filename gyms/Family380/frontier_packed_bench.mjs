// Native CPU benchmark for direct packed frontier lookup. Node >=18.
import {performance} from 'node:perf_hooks';
import os from 'node:os';
import assert from 'node:assert/strict';
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const G=fastEnvelope380(),S=sliceBisection380(),K=witnessCodec380(),P=packedFrontier380(),M=compactControl380(G,S,frontierControl380,K,P);
const roots=Array.from({length:16},(_,i)=>M.makeRoot(38021100+i)),reps=5;
const configs=[
 {id:"point",arm:"point",packed:false},
 ...["transport","scoped","universal"].flatMap(arm=>[
  {id:arm+"_expanded",arm,packed:false},
  {id:arm+"_packed",arm,packed:true},
  {id:arm+"_packed_bigint",arm,packed:true,numberPath:false}
 ])
];
function run(c){
 let a={correct:0,requests:0,work:0,cache_bytes:0,failed:0};
 for(let root of roots){
  let r=M.policy(root,"binary",128,c.arm,null,{live:true,packed:c.packed,numberPath:c.numberPath??true});
  a.correct+=r.correct;a.requests+=r.requests;a.work+=r.work;a.cache_bytes=Math.max(a.cache_bytes,r.cache_bytes);a.failed+=r.build_failures;
 }
 assert.equal(a.correct,a.requests);assert.ok(a.cache_bytes<=128);return a
}
const med=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
function bench(configs,run){
 const expected=new Map(),samples=new Map();
 for(let c of configs){expected.set(c.id,run(c));samples.set(c.id,[])}
 for(let rep=0;rep<reps;rep++){
  let order=configs.slice(rep%configs.length).concat(configs.slice(0,rep%configs.length));if(rep%2)order.reverse();
  for(let c of order){
   if(global.gc)global.gc();
   let before=process.memoryUsage(),cpu0=process.cpuUsage(),t0=performance.now(),r=run(c),ms=performance.now()-t0,cpu=process.cpuUsage(cpu0),after=process.memoryUsage();
   assert.deepEqual(r,expected.get(c.id));samples.get(c.id).push({ms,cpu_ms:(cpu.user+cpu.system)/1000,rss_before:before.rss,rss_after:after.rss,heap_before:before.heapUsed,heap_after:after.heapUsed});
  }
 }
 return configs.map(c=>{const s=samples.get(c.id);return {...c,...expected.get(c.id),median_ms:med(s.map(x=>x.ms)),min_ms:Math.min(...s.map(x=>x.ms)),max_ms:Math.max(...s.map(x=>x.ms)),median_cpu_ms:med(s.map(x=>x.cpu_ms)),samples:s}})
}
const rows=bench(configs,run);
for(let arm of ["transport","scoped","universal"]){
 const a=rows.find(r=>r.id===arm+"_expanded");
 for(let suffix of ["packed","packed_bigint"]){let b=rows.find(r=>r.id===arm+"_"+suffix);for(let k of ["correct","requests","work","cache_bytes","failed"])assert.equal(a[k],b[k])}
}
// High-reuse lookup-only test: identical immutable receipts and requests,
// each opened once outside the repeated classification loop. The expanded
// transport API revalidates its prefix per call, the packed view once.
const items=roots.map(root=>{
 let f=G.anchorFrontier(root.N,root.R,root.epochs[0].history),payload=K.encode(f).payload,history=root.epochs.at(-1).history,requests=root.epochs.flatMap(e=>e.batch);
 return {f:K.decode(payload).frontier,payload,history,requests};
});
const repeat=64,lookupConfigs=[{id:"expanded"},{id:"packed"},{id:"packed_bigint"}];
function lookupRun(c){
 const views=c.id==="expanded"?null:items.map(x=>P.open(x.payload,x.history,{numberPath:c.id==="packed"}));
 let correct=0,checksum=0,checks=0,suffix=0;
 for(let t=0;t<repeat;t++)for(let i=0;i<items.length;i++){
  let x=items[i];
  for(let r of x.requests){
   let q=views?views[i].lookup(r.q,r.F,{witness:false}):G.frontierTransport(x.f,x.history,r.q,r.F);
   correct++;checksum+=q.status==="certified"?1:q.status==="unknown"?3:7+(q.slot??0);checks+=q.checks;suffix+=q.suffix_checks??0;
  }
 }
 return {lookups:correct,checksum,checks,suffix}
}
const lookup=bench(lookupConfigs,lookupRun);
for(let r of lookup)for(let k of ["lookups","checksum","checks","suffix"])assert.equal(r[k],lookup[0][k]);
console.log(JSON.stringify({scope:"native CPU microbenchmark, real fallback, five rotated repetitions; lookup workload repeats public queries on fixed frontiers; memory snapshots not peaks; no neural or production throughput claim",environment:{node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model??"unknown",available_parallelism:os.availableParallelism?.(),gc:typeof global.gc==="function"},roots:roots.length,reps,lookup_repeat:repeat,rows,lookup},null,2));
