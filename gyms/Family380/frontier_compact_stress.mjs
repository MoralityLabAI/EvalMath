// Post-exposure compact frontier tight-cap and incremental encoding audit.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {compactControl380} from './frontier_compact_control.mjs';
const compactStress380=function compactStress380(G,S,C,K,F){
 const ck=(v,m)=>{if(!v)throw Error(m)},ser=K.serial,receipt=K.receipt,M=F(G,S,C,K);
 const samePayload=(a,b)=>a===null&&b===null||a!==null&&b!==null&&a.length===b.length&&a.every((x,i)=>x===b[i]);
 const init=()=>({payload:null,lastFallback:0}),sum=(r,k)=>r.reduce((s,x)=>s+(x[k]??0),0);
 const roots=Array.from({length:16},(_,i)=>M.makeRoot(38020100+i)),rows=[];
 for(let cap of [16,32,64,128])for(let arm of ["transport","scoped","universal"]){
  let cold=[],gated=[],avoided=0;
  for(let root of roots){
   let a=init(),b=init();
   for(let e of root.epochs){
    let action=arm==="transport"?a.payload===null?"U":"T":arm==="scoped"?"S":"U";
    let x=M.execute(root,e,a,action,"binary",cap),y=M.execute(root,e,b,action,"binary",cap,{precheck:true});
    ck(samePayload(x.next.payload,y.next.payload)&&x.next.lastFallback===y.next.lastFallback,"veto changed transition");
    ck(x.work.correct===x.work.requests&&y.work.correct===y.work.requests,"classification");
    if(y.work.precheck_vetoes){ck(x.work.build_failures===1&&x.work.peak_candidate_bytes>cap&&y.work.builds+y.work.repairs===0,"invalid preconstruction veto");avoided++}
    cold.push(x.work);gated.push(y.work);a=x.next;b=y.next;
   }
  }
  rows.push({cap,arm,epochs:cold.length,requests:sum(cold,"requests"),cold_work:sum(cold,"work"),gated_work:sum(gated,"work"),cold_failures:sum(cold,"build_failures"),gated_failures:sum(gated,"build_failures"),avoided,checks:sum(gated,"precheck_label_tests"),prechecks:sum(gated,"precheck_calls"),encoded_bytes:sum(gated,"encoded_bytes"),avoided_encode_bytes:sum(gated,"avoided_encode_bytes"),peak_bytes:Math.max(...gated.map(x=>x.cache_bytes)),exact:true})
 }
 // Exercise actual new-history repair and cross-scope transitions. Reused
 // bytes come from decoder spans, not synthetic matching size estimates.
 let incremental={transitions:0,cold_bytes:0,incremental_bytes:0,record_hits:0,history_hits:0,copied_bytes:0,cold_measured_ints:0,incremental_measured_ints:0,cold_written_ints:0,incremental_written_ints:0,exact:true};
 for(let root of roots){
  let prior=null;
  for(let [i,e] of root.epochs.entries()){
   let focus=i===0?null:i===1?[0]:null;
   let f=G.anchorFrontier(root.N,root.R,e.history,{focus,prior:prior?.frontier??null,allowScopeChange:true,nodeCap:3000});
   ck(f.status==="complete","unexpected repair cap");
   let p=K.encode(f,{prior}),q=K.encode(f);
   ck(samePayload(p.payload,q.payload)&&K.same(K.receipt(f),K.decode(p.payload).frontier),"incremental/cold repair mismatch");
   incremental.transitions++;incremental.cold_bytes+=q.length;incremental.incremental_bytes+=p.length;
   for(let k of ["record_hits","history_hits","copied_bytes"])incremental[k]+=p.stats[k];
   incremental.cold_measured_ints+=q.stats.measured_ints;incremental.incremental_measured_ints+=p.stats.measured_ints;
   incremental.cold_written_ints+=q.stats.written_ints;incremental.incremental_written_ints+=p.stats.written_ints;
   prior=K.decode(p.payload);
  }
 }
 // Empty-transcript complete frontiers: high dimension and multi-byte
 // masks, demand zero and large integer varints. Direct singleton theorem
 // supplies the exact frontier; no hypothesis enumeration.
 const wide=[];
 for(let [N,R] of [[9,0n],[65,1n],[65,10n**100n]]){
  let records=Array.from({length:2*N},(_,slot)=>({slot,demand:R,relative:Array.from({length:2*N},(_,i)=>i).filter(i=>(i>>1)!==(slot>>1)).map(i=>[i,null]),witness:Array.from({length:2*N},(_,i)=>i===slot?R:null)}));
  let f={status:"complete",N,R,focus:null,history:[],records},e=K.encode(f),d=K.decode(e.payload);
  ck(K.same(receipt(f),d.frontier),"wide bit mask round trip");
  for(let focus of [[],[N-1],Array.from({length:N},(_,i)=>i)]){
   let q={numerators:Array(N).fill(0n),denominator:1n};
   ck(ser(G.frontierPoint(f,q,focus))===ser(G.frontierPoint(d.frontier,q,focus)),"wide lookup");
  }
  wide.push({N,R:String(R),records:records.length,json_bytes:ser(receipt(f)).length,binary_bytes:e.length});
 }
 return {scope:"post-exposure tight-budget exact bound and codec stress; reused development roots, no new confirmation",rows,incremental,wide}
};
console.log(JSON.stringify(compactStress380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380(),compactControl380),null,2));
