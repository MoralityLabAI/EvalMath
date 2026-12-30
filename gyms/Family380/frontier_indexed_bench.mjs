// Native CPU benchmark for transient indexed frontier execution. Node >=18.
import {performance} from 'node:perf_hooks';
import os from 'node:os';
import assert from 'node:assert/strict';
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {packedRepair380} from './frontier_packed_repair.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const G=fastEnvelope380(),S=sliceBisection380(),K=witnessCodec380(),P=packedFrontier380(),R=packedRepair380(G,K,P),M=compactControl380(G,S,frontierControl380,K,P,R);
const roots=Array.from({length:16},(_,i)=>M.makeRoot(38023100+i)),reps=5;
const modes=[
 {id:"expanded",opt:{}},
 {id:"streaming",opt:{packed:true}},
 {id:"indexed",opt:{packed:true,indexed:true}},
 {id:"memo",opt:{packed:true,indexed:true,memoSuffix:true}},
 {id:"memo_bigint",opt:{packed:true,indexed:true,memoSuffix:true,numberPath:false}},
 {id:"memo_repair",opt:{packed:true,indexed:true,memoSuffix:true,packedRepair:true}}
];
const configs=[{id:"point",arm:"point",opt:{}},...["transport","scoped","universal"].flatMap(arm=>modes.map(m=>({id:arm+"_"+m.id,arm,opt:m.opt})))];
function run(c){
 let a={correct:0,requests:0,work:0,cache_bytes:0,failed:0,actual_suffix_checks:0,memo_hits:0,decoded_records:0,dirty_materializations:0,peak_typed_index_bytes:0};
 for(let root of roots){
  let r=M.policy(root,"binary",128,c.arm,null,{...c.opt,live:true});
  a.correct+=r.correct;a.requests+=r.requests;a.work+=r.work;a.cache_bytes=Math.max(a.cache_bytes,r.cache_bytes);a.failed+=r.build_failures;
  a.actual_suffix_checks+=r.packed_actual_suffix_checks;a.memo_hits+=r.packed_suffix_memo_hits;a.decoded_records+=r.decoded_records;a.dirty_materializations+=r.repair_materializations;
  for(let e of r.epochs)a.peak_typed_index_bytes=Math.max(a.peak_typed_index_bytes,e.packed_index_bytes);
 }
 assert.equal(a.correct,a.requests);assert.ok(a.cache_bytes<=128);return a
}
const med=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
function bench(cs,fn){
 const expected=new Map(),samples=new Map();
 for(let c of cs){expected.set(c.id,fn(c));samples.set(c.id,[])}
 for(let rep=0;rep<reps;rep++){
  let order=cs.slice(rep%cs.length).concat(cs.slice(0,rep%cs.length));if(rep%2)order.reverse();
  for(let c of order){
   if(global.gc)global.gc();
   let before=process.memoryUsage(),cpu0=process.cpuUsage(),t0=performance.now(),r=fn(c),ms=performance.now()-t0,cpu=process.cpuUsage(cpu0),after=process.memoryUsage();
   assert.deepEqual(r,expected.get(c.id));samples.get(c.id).push({ms,cpu_ms:(cpu.user+cpu.system)/1000,rss_before:before.rss,rss_after:after.rss,heap_before:before.heapUsed,heap_after:after.heapUsed,array_buffers_before:before.arrayBuffers,array_buffers_after:after.arrayBuffers});
  }
 }
 return cs.map(c=>{let s=samples.get(c.id);return {...c,...expected.get(c.id),median_ms:med(s.map(x=>x.ms)),min_ms:Math.min(...s.map(x=>x.ms)),max_ms:Math.max(...s.map(x=>x.ms)),median_cpu_ms:med(s.map(x=>x.cpu_ms)),samples:s}})
}
const rows=bench(configs,run);
for(let arm of ["transport","scoped","universal"]){
 const a=rows.find(r=>r.id===arm+"_expanded");
 for(let b of rows.filter(r=>r.arm===arm))for(let k of ["correct","requests","work","cache_bytes","failed"])assert.equal(a[k],b[k]);
}
const items=roots.map(root=>{
 let f=G.anchorFrontier(root.N,root.R,root.epochs[0].history),payload=K.encode(f).payload,history=root.epochs.at(-1).history,requests=root.epochs.flatMap(e=>e.batch);
 return {f:K.decode(payload).frontier,payload,history,requests};
});
const repeat=64,lookupModes=modes.filter(x=>x.id!=="memo_repair");
function lookupRun(c){
 const views=c.id==="expanded"?null:items.map(x=>P.open(x.payload,x.history,c.opt));
 let count=0,checksum=0,checks=0,suffix=0;
 for(let t=0;t<repeat;t++)for(let i=0;i<items.length;i++)for(let r of items[i].requests){
  const x=items[i],q=views?views[i].lookup(r.q,r.F,{witness:false}):G.frontierTransport(x.f,x.history,r.q,r.F);
  count++;checksum+=q.status==="certified"?1:q.status==="unknown"?3:7+(q.slot??0);checks+=q.checks;suffix+=q.suffix_checks??0;
 }
 let actual_suffix_checks=views?views.reduce((s,v)=>s+v.stats.actual_suffix_checks,0):suffix;
 let memo_hits=views?views.reduce((s,v)=>s+v.stats.suffix_memo_hits,0):0,typed_bytes=views?views.reduce((s,v)=>s+v.stats.index_bytes,0):0;
 return {lookups:count,checksum,checks,suffix,actual_suffix_checks,memo_hits,typed_bytes}
}
const lookup=bench(lookupModes,lookupRun);
for(let b of lookup)for(let k of ["lookups","checksum","checks","suffix"])assert.equal(lookup[0][k],b[k]);
console.log(JSON.stringify({scope:"native microbenchmark, live exact fallback, same retained receipt/cost; fixed repeated lookup includes transient view open; typed index bytes exclude JS overhead; memory snapshots not peaks",environment:{node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model??"unknown",available_parallelism:os.availableParallelism?.(),gc:typeof global.gc==="function"},roots:roots.length,reps,lookup_repeat:repeat,rows,lookup},null,2));
