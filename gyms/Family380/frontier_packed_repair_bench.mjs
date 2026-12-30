// Native CPU benchmark for selective packed repair. Node >=18.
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
const roots=Array.from({length:16},(_,i)=>M.makeRoot(38022100+i)),reps=5;
const configs=["transport","scoped","universal"].flatMap(arm=>[
 {id:arm+"_expanded",arm,packed:false,packedRepair:false},
 {id:arm+"_packed",arm,packed:true,packedRepair:false},
 {id:arm+"_repair",arm,packed:true,packedRepair:true}
]);
function run(c){
 let a={correct:0,requests:0,work:0,cache_bytes:0,failed:0,decoded_records:0,dirty_materializations:0,clean_records:0};
 for(let root of roots){
  let r=M.policy(root,"binary",128,c.arm,null,{live:true,packed:c.packed,packedRepair:c.packedRepair});
  a.correct+=r.correct;a.requests+=r.requests;a.work+=r.work;a.cache_bytes=Math.max(a.cache_bytes,r.cache_bytes);a.failed+=r.build_failures;
  a.decoded_records+=r.decoded_records;a.dirty_materializations+=r.repair_materializations;a.clean_records+=r.repair_clean_records;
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
 let a=rows.find(r=>r.id===arm+"_expanded");
 for(let suffix of ["packed","repair"]){let b=rows.find(r=>r.id===arm+"_"+suffix);for(let k of ["correct","requests","work","cache_bytes","failed"])assert.equal(a[k],b[k])}
}
// Same-scope append and duplicate repair-only workloads. Use the exact
// same trusted prior payload and full new public history for both arms.
const items=[];
for(let root of roots)for(let focus of [null,[0]])for(let t=0;t<root.epochs.length-1;t++){
 let prior=G.anchorFrontier(root.N,root.R,root.epochs[t].history,{focus});
 let payload=K.encode(prior).payload;
 for(let history of [root.epochs[t+1].history,prior.history.concat(prior.history.at(-1))]){
  let f=G.anchorFrontier(root.N,root.R,history,{focus,prior});
  let expected=K.encode(f).payload;
  items.push({N:root.N,R:root.R,focus,history,payload,expected,nodes:f.stats.nodes});
 }
}
const repeat=8,repairConfigs=[{id:"expanded"},{id:"packed_repair"}];
function repairRun(c){
 let bytes=0,nodes=0,repairs=0;
 for(let t=0;t<repeat;t++)for(let x of items){
  let e,n;
  if(c.id==="expanded"){
   let d=K.decode(x.payload),f=G.anchorFrontier(x.N,x.R,x.history,{focus:x.focus,prior:d.frontier});
   e=K.encode(f,{prior:d});n=f.stats.nodes;
  }else{let r=R.repair(x.N,x.R,x.history,x.focus,x.payload);assert.equal(r.status,"complete");e=r;n=r.stats.nodes}
  assert.equal(n,x.nodes);assert.equal(e.payload.length,x.expected.length);assert.ok(e.payload.every((v,i)=>v===x.expected[i]));
  nodes+=n;bytes+=e.payload.length;repairs++;
 }
 return {repairs,nodes,bytes}
}
const repair=bench(repairConfigs,repairRun);
for(let k of ["repairs","nodes","bytes"])assert.equal(repair[0][k],repair[1][k]);
console.log(JSON.stringify({scope:"native CPU microbenchmark on public roots; live fallback, same exact payload/cost; repeated repair-only workload, timing and process snapshots not peak resident memory",environment:{node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model??"unknown",available_parallelism:os.availableParallelism?.(),gc:typeof global.gc==="function"},roots:roots.length,reps,repair_repeat:repeat,rows,repair},null,2));
