// Matched direct packed/expanded policy trajectories, Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const packedPolicy380=function packedPolicy380(G,S,C,K,P,F){
 const ck=(v,m)=>{if(!v)throw Error(m)},M=F(G,S,C,K,P),same=(a,b)=>a===null&&b===null||a!==null&&b!==null&&a.length===b.length&&a.every((x,i)=>x===b[i]),init=()=>({payload:null,lastFallback:0});
 const fields=["work","nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks","prefix_checks","lookup_checks","serialization_units","cache_bytes","peak_candidate_bytes","builds","repairs","build_failures","over_cap","incomplete","evictions","cache_uses","unknowns","fallbacks","point_calls","correct","requests","encoded_bytes","measured_ints","written_ints","copied_bytes","history_hits","record_hits","avoided_encode_bytes"];
 const extra=["decoded_bytes","decoded_records","decoded_history","read_ints","packed_open_bytes","packed_open_ints","packed_indexed_records","packed_prefix_checks","packed_lookup_calls","packed_lookup_bytes","packed_lookup_ints","packed_focus_slot_tests","packed_suffix_slot_tests","packed_materializations","packed_number_calls","packed_bigint_calls","packed_number_suffix_scans","packed_bigint_suffix_scans","repair_expansions"];
 const roots=Array.from({length:16},(_,i)=>M.makeRoot(38021100+i)),rows=[];
 let audit={roots:roots.length,trajectories:0,epochs:0,exact_classifications:0,field_checks:0,payload_checks:0,forced_bigint_epochs:0,live_epochs:0};
 for(let cap of [32,64,128,1024])for(let arm of ["point","transport","scoped","universal"]){
  let sums={expanded:{},packed:{},bigint:{}};
  for(let root of roots){
   let a=init(),b=init(),c=init();audit.trajectories++;
   for(let epoch of root.epochs){
    let action=arm==="point"?"P":arm==="transport"?a.payload===null?"U":"T":arm==="scoped"?"S":"U";
    // Use live graph fallback on a subset as a guard against receipt-only
    // accounting. Native benchmark uses live for all configurations.
    const live=root.seed%4===0;
    let x=M.execute(root,epoch,a,action,"binary",cap,{live}),y=M.execute(root,epoch,b,action,"binary",cap,{packed:true,live}),z=M.execute(root,epoch,c,action,"binary",cap,{packed:true,numberPath:false,live});
    for(let q of [y,z]){
     for(let k of fields){ck(q.work[k]===x.work[k],"packed reference mismatch "+k);audit.field_checks++}
     ck(same(x.next.payload,q.next.payload)&&x.next.lastFallback===q.next.lastFallback,"packed next state");audit.payload_checks++;
     ck(q.work.correct===q.work.requests&&q.work.cache_bytes<=cap&&q.work.packed_materializations===0,"packed status-only/cap");
    }
    ck(x.work.correct===x.work.requests,"expanded exact");audit.epochs++;audit.forced_bigint_epochs++;if(live)audit.live_epochs++;audit.exact_classifications+=3*x.work.correct;
    for(let [label,q] of [["expanded",x],["packed",y],["bigint",z]])for(let k of fields.concat(extra)){
     if(k==="cache_bytes"||k==="peak_candidate_bytes")sums[label][k]=Math.max(sums[label][k]??0,q.work[k]??0);
     else sums[label][k]=(sums[label][k]??0)+(q.work[k]??0)
    }
    a=x.next;b=y.next;c=z.next
   }
  }
  rows.push({cap,arm,...sums});
 }
 return {scope:"matched fresh public exact policy trajectories, expanded versus direct packed and forced BigInt; legacy work proxy unchanged; actual counters separate",audit,rows};
};
console.log(JSON.stringify(packedPolicy380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380(),packedFrontier380(),compactControl380),null,2));
