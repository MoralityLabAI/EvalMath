// Post-exposure cache-limit and scope-switch engineering stress; original fit frozen.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
const budgetStress=function budgetStress(G,S,C){
 const ck=(v,m)=>{if(!v)throw Error(m)};
 const base=C(G,S),roots=Array.from({length:24},(_,i)=>base.makeRoot(38014000+i)),fit=base.train(roots,{exportPackets:true}),dev=Array.from({length:12},(_,i)=>base.makeRoot(38014100+i));
 const inputs=new Set(fit.packets.map(p=>JSON.stringify(p.input,(_,v)=>typeof v==="bigint"?v.toString():v)));
 ck(fit.packets.length===72&&inputs.size===72&&fit.packets.every(p=>p.verification.all_actions_exact),"public export audit");
 let rows=[];
 for(let cap of [512,1024,4096])for(let crossScope of [false,true]){
  const c=C(G,S,{cacheCap:cap,crossScope});
  for(let arm of ["point","transport","scoped","heuristic","fitted"]){
   const r=dev.map(root=>c.run(root,arm,fit));
   ck(r.every(x=>x.correct===x.requests&&x.cache_bytes<=cap),"cap stress integrity");
   const sum=k=>r.reduce((s,x)=>s+(x[k]??0),0);
   rows.push({cap,crossScope,arm,work:sum("work"),nodes:sum("nodes"),correct:sum("correct"),requests:sum("requests"),build_failures:sum("build_failures"),scope_changes:sum("scope_changes"),fallbacks:sum("fallbacks"),peak_retained:Math.max(...r.map(x=>x.cache_bytes)),peak_candidate:Math.max(...r.map(x=>x.peak_candidate_bytes))});
  }
 }
 return {scope:"post-exposure engineering stress on original public development roots; original fit frozen at 4096-byte training cap, no refitting or new confirmation",packets:{count:fit.packets.length,unique_inputs:inputs.size,all_exact:true},rows}
};
console.log(JSON.stringify(budgetStress(fastEnvelope380(),sliceBisection380(),frontierControl380),null,2));
