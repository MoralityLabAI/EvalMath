// Native CPU benchmark for EXTREMAL-23. Matched expanded preparation/memo controls.
import {performance} from 'node:perf_hooks';
import os from 'node:os';
import assert from 'node:assert/strict';
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {preparedFrontier380} from './frontier_prepared.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const G=fastEnvelope380(),S=sliceBisection380(),K=witnessCodec380(),P=packedFrontier380(),E=preparedFrontier380(),M=compactControl380(G,S,frontierControl380,K,P,null,E);
const roots=Array.from({length:16},(_,i)=>M.makeRoot(38024100+i)),reps=5;
const modes=[
 {id:"reference",opt:{}},
 {id:"prepared",opt:{prepared:true}},
 {id:"prepared_memo",opt:{prepared:true,preparedMemo:true}},
 {id:"sparse_memo",opt:{packed:true,indexed:true,memoSuffix:true}}
];
const configs=[{id:"point",arm:"point",opt:{}},...["transport","scoped","universal"].flatMap(arm=>modes.map(m=>({id:arm+"_"+m.id,arm,opt:m.opt})))];
function run(c){
 let a={correct:0,requests:0,work:0,cache_bytes:0,failed:0,actual_suffix_checks:0,memo_hits:0,prepared_prefix_checks:0};
 for(let root of roots){
  const r=M.policy(root,"binary",128,c.arm,null,{live:true,...c.opt});
  a.correct+=r.correct;a.requests+=r.requests;a.work+=r.work;a.cache_bytes=Math.max(a.cache_bytes,r.cache_bytes);a.failed+=r.build_failures;
  a.actual_suffix_checks+=r.prepared_actual_suffix_checks+r.packed_actual_suffix_checks;
  a.memo_hits+=r.prepared_suffix_memo_hits+r.packed_suffix_memo_hits;
  a.prepared_prefix_checks+=r.prepared_prefix_checks+r.packed_prefix_checks;
 }
 assert.equal(a.correct,a.requests);assert.ok(a.cache_bytes<=128);return a
}
const med=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
function bench(cs,fn){
 let expected=new Map(),samples=new Map();
 for(let c of cs){let {timing,...r}=fn(c);expected.set(c.id,r);samples.set(c.id,[])}
 for(let rep=0;rep<reps;rep++){
  let order=cs.slice(rep%cs.length).concat(cs.slice(0,rep%cs.length));if(rep%2)order.reverse();
  for(let c of order){
   if(global.gc)global.gc();
   let before=process.memoryUsage(),cpu0=process.cpuUsage(),t0=performance.now(),{timing,...r}=fn(c),ms=performance.now()-t0,cpu=process.cpuUsage(cpu0),after=process.memoryUsage();
   assert.deepEqual(r,expected.get(c.id));samples.get(c.id).push({ms,cpu_ms:(cpu.user+cpu.system)/1000,...(timing??{}),rss_before:before.rss,rss_after:after.rss,heap_before:before.heapUsed,heap_after:after.heapUsed});
  }
 }
 return cs.map(c=>{const s=samples.get(c.id);return {...c,...expected.get(c.id),median_ms:med(s.map(x=>x.ms)),min_ms:Math.min(...s.map(x=>x.ms)),max_ms:Math.max(...s.map(x=>x.ms)),median_cpu_ms:med(s.map(x=>x.cpu_ms)),...(s[0].prepare_ms===undefined?{}:{median_prepare_ms:med(s.map(x=>x.prepare_ms)),median_loop_ms:med(s.map(x=>x.loop_ms))}),samples:s}})
}
const rows=bench(configs,run);
for(let arm of ["transport","scoped","universal"]){let a=rows.find(r=>r.id===arm+"_reference");for(let b of rows.filter(r=>r.arm===arm))for(let k of ["correct","requests","work","cache_bytes","failed"])assert.equal(a[k],b[k])}
const items=roots.map(root=>{
 let f=G.anchorFrontier(root.N,root.R,root.epochs[0].history),payload=K.encode(f).payload,history=root.epochs.at(-1).history,requests=root.epochs.flatMap(e=>e.batch);
 return {f:K.decode(payload).frontier,payload,history,requests};
});
const repeat=64;
function lookupRun(c){
 const t0=performance.now();
 const views=c.id==="reference"?null:items.map(x=>c.id==="sparse_memo"?P.open(x.payload,x.history,c.opt):E.prepare(x.f,x.history,{memoSuffix:c.id==="prepared_memo"}));
 const t1=performance.now();
 let lookups=0,checksum=0,checks=0,suffix=0;
 for(let t=0;t<repeat;t++)for(let i=0;i<items.length;i++)for(let r of items[i].requests){
  let x=items[i],q=views?views[i].lookup(r.q,r.F,{witness:false}):G.frontierTransport(x.f,x.history,r.q,r.F);
  lookups++;checksum+=q.status==="certified"?1:q.status==="unknown"?3:7+(q.slot??0);checks+=q.checks;suffix+=q.suffix_checks??0;
 }
 const t2=performance.now();
 return {lookups,checksum,checks,suffix,actual_suffix_checks:views?views.reduce((s,v)=>s+v.stats.actual_suffix_checks,0):suffix,memo_hits:views?views.reduce((s,v)=>s+v.stats.suffix_memo_hits,0):0,timing:{prepare_ms:t1-t0,loop_ms:t2-t1}}
}
const lookup=bench(modes,lookupRun);
for(let b of lookup)for(let k of ["lookups","checksum","checks","suffix"])assert.equal(b[k],lookup[0][k]);
console.log(JSON.stringify({scope:"native public fixed-root CPU timing, live fallback; lookup-only expanded input already decoded, sparse view opening included; preparation/loop time separate, process snapshots not peaks",environment:{node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model??"unknown",available_parallelism:os.availableParallelism?.(),gc:typeof global.gc==="function"},roots:roots.length,reps,lookup_repeat:repeat,rows,lookup},null,2));
