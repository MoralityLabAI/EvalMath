// Native Node-only timing harness for EXTREMAL-19. CPU, no paid inference.
// Root generation, expected-label audit, warmup and explicit GC are outside timings.
import {performance} from 'node:perf_hooks';
import os from 'node:os';
import assert from 'node:assert/strict';
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {compactControl380} from './frontier_compact_control.mjs';

const G=fastEnvelope380(),S=sliceBisection380(),M=compactControl380(G,S,frontierControl380,witnessCodec380());
const roots=Array.from({length:16},(_,i)=>M.makeRoot(38020100+i));
const configs=[
 {id:"point",format:"json",cap:128,arm:"point"},
 {id:"json_transport_128",format:"json",cap:128,arm:"transport"},
 {id:"json_transport_1024",format:"json",cap:1024,arm:"transport"},
 {id:"json_transport_4096",format:"json",cap:4096,arm:"transport"},
 {id:"binary_transport_128",format:"binary",cap:128,arm:"transport"},
 {id:"binary_scoped_128",format:"binary",cap:128,arm:"scoped"},
 {id:"binary_universal_128",format:"binary",cap:128,arm:"universal"}
];
const reps=5;
function run(c,live){
 let a={correct:0,requests:0,work:0,cache_bytes:0,failed:0};
 for(let root of roots){
  const r=M.policy(root,c.format,c.cap,c.arm,null,{live});
  a.correct+=r.correct;a.requests+=r.requests;a.work+=r.work;a.cache_bytes=Math.max(a.cache_bytes,r.cache_bytes);a.failed+=r.build_failures;
 }
 assert.equal(a.correct,a.requests);assert.ok(a.cache_bytes<=c.cap);return a
}
const expected=new Map(),samples=new Map();
for(let c of configs){
 const reference=run(c,false),warm=run(c,true);assert.deepEqual(warm,reference);
 expected.set(c.id,reference);samples.set(c.id,[]);
}
for(let rep=0;rep<reps;rep++){
 // Deterministic rotated/reversed order to reduce systematic ordering bias.
 let order=configs.slice(rep%configs.length).concat(configs.slice(0,rep%configs.length));if(rep%2)order.reverse();
 for(let c of order){
  if(global.gc)global.gc();
  const before=process.memoryUsage(),cpu0=process.cpuUsage(),t0=performance.now(),r=run(c,true),ms=performance.now()-t0,cpu=process.cpuUsage(cpu0),after=process.memoryUsage();
  assert.deepEqual(r,expected.get(c.id));
  samples.get(c.id).push({ms,cpu_ms:(cpu.user+cpu.system)/1000,rss_before:before.rss,rss_after:after.rss,heap_before:before.heapUsed,heap_after:after.heapUsed,array_buffers_before:before.arrayBuffers,array_buffers_after:after.arrayBuffers});
 }
}
const median=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
const rows=configs.map(c=>{const s=samples.get(c.id);return {...c,...expected.get(c.id),median_ms:median(s.map(x=>x.ms)),min_ms:Math.min(...s.map(x=>x.ms)),max_ms:Math.max(...s.map(x=>x.ms)),median_cpu_ms:median(s.map(x=>x.cpu_ms)),samples:s}});
console.log(JSON.stringify({scope:"native microbenchmark on public fixed roots; real pointwise fallback, exact checks; RSS/heap snapshots not peaks or cache-only allocations; no production or neural speed claim",environment:{node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model??"unknown",available_parallelism:os.availableParallelism?.(),gc:typeof global.gc==="function"},reps,roots:roots.length,rows},null,2));
