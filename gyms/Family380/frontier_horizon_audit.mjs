// Post-exposure exact finite-horizon diagnosis and direct action-sequence audit.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {horizon380} from './frontier_horizon.mjs';
const horizonAudit=function horizonAudit(G,S,C,Hf){
 const ck=(v,m)=>{if(!v)throw Error(m)},A=["P","T","U","S"],H=Hf(G,S,C),base=C(G,S);
 const r=H.campaign(),p=r.rows,capPairs=[],capInvariance={teacher_equal:0,teacher_different:0,fitted_immediate_different_action_roots:0,fitted_horizon_different_action_roots:0};
 const seq=x=>x.epochs.map(e=>e.action).join("");
 for(let i=0;i<12;i++){
  let seed=38017100+i,rows={};
  for(let arm of ["DP","myopic","fitted_immediate","fitted_horizon"]){
   let a=p.find(x=>x.seed===seed&&x.cap===2048&&x.arm===arm),b=p.find(x=>x.seed===seed&&x.cap===4096&&x.arm===arm);
   rows[arm]={work2048:a.work,work4096:b.work,seq2048:seq(a),seq4096:seq(b),delta:b.work-a.work};
   if(arm==="DP")capInvariance[a.work===b.work?"teacher_equal":"teacher_different"]++;
   else if(arm.startsWith("fitted")&&seq(a)!==seq(b))capInvariance[arm+"_different_action_roots"]++;
  }
  capPairs.push({seed,kind:p.find(x=>x.seed===seed).kind,rows})
 }
 let brute={root_caps:0,action_sequences:0,executed_transitions:0,states:0,feature_checks:0};
 for(let seed of [38017100,38017101,38017102,38017103])for(let cap of [512,4096]){
  const root=base.makeRoot(seed),c=C(G,S,{cacheCap:cap}),d=H.teacher(c,root,cap);
  let best=Infinity,leaves=0;
  function walk(i,state,cost){
   if(i===root.epochs.length){best=Math.min(best,cost);leaves++;return}
   for(let a of A){let o=c.execute(root,root.epochs[i],state,a);brute.executed_transitions++;ck(o.work.correct===o.work.requests&&o.work.cache_bytes<=cap,"brute validity");walk(i+1,o.next,cost+o.work.work)}
  }
  walk(0,{cache:null,lastFallback:0},0);ck(leaves===64&&best===d.top.value,"direct exhaustive state-merge audit");
  brute.root_caps++;brute.action_sequences+=leaves;brute.states+=d.states.length;
  for(let s of d.states){
   // Future content unavailable; preserve horizon length and replace only
   // future entries with throwing accessors, so hidden access is detected.
   let guarded={...root,epochs:root.epochs.map((e,i)=>i<=s.i?e:new Proxy({}, {get(){throw Error("future epoch accessed")}}))};
   let x=H.features(c,guarded,s.i,s.state,cap);
   ck(JSON.stringify(x)===JSON.stringify(s.x),"future-blind features");brute.feature_checks++;
  }
 }
 const totals=r.summary.reduce((s,x)=>{s[x.arm]=(s[x.arm]??0)+x.work;return s},{});
 const byKind={};
 for(let arm of ["fitted_immediate","fitted_horizon","DP","myopic"])for(let k of ["sparse","focused","mixed","shift"]){
  let q=p.filter(x=>x.arm===arm&&x.kind===k);byKind[arm+"_"+k]=q.reduce((s,x)=>s+x.work,0)
 }
 return {scope:"post-exposure diagnosis on public development roots; no tuning or new confirmation",capInvariance,capPairs,brute,totals,byKind,correct:r.summary.reduce((s,x)=>s+x.correct,0),requests:r.summary.reduce((s,x)=>s+x.requests,0)}
};
console.log(JSON.stringify(horizonAudit(fastEnvelope380(),sliceBisection380(),frontierControl380,horizon380),null,2));
