// EXTREMAL-15 cap-aware preconstruction admission pilot. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
const admission380=function admission380(G,S,C){
 const ck=(x,m)=>{if(!x)throw Error(m)},A=["P","T","U","S"],caps=[512,1024,2048,4096],lambda=2;
 const bytes=x=>JSON.stringify(x,(_,v)=>typeof v==="bigint"?String(v):v).length;
 const key=F=>F.join(",");
 const init=()=>({cache:null,lastFallback:0});
 function modal(batch){let m=new Map();for(const r of batch){let k=key(r.F);if(!m.has(k))m.set(k,{F:r.F,n:0});m.get(k).n++}return [...m.values()].sort((a,b)=>b.n-a.n||key(a.F).localeCompare(key(b.F)))[0].F}
 function rng(seed){let s=seed>>>0;return n=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return(s>>>8)%n}}
 // A lower bound on the serialized size of any complete target frontier.
 // Every known-possible nuisance slot needs a covering record. Every
 // record field has at least the length of the short placeholder below.
 function lower(root,e,state){
  let {N,R}=root,history=e.history,F=modal(e.batch),possible=new Set(),checks=0;
  function legal(h){for(const q of history){checks++;if(!S.compatible(h,q,q.label))return false}return true}
  for(let j=0;j<2*N;j++){let h=Array(2*N).fill(null);h[j]=-R;if(legal(h))possible.add(j)}
  if(state.cache)for(let r of state.cache.records)if(legal(r.witness))for(let j=0;j<2*N;j++)if(r.witness[j]!==null)possible.add(j);
  function size(focus){
   let isF=i=>focus!==null&&focus.includes(i);
   let rows=[...possible].filter(j=>!isF(j>>1)).sort((a,b)=>a-b).map(j=>({slot:j,demand:0n,relative:Array.from({length:2*N},(_,i)=>i).filter(i=>(i>>1)!==(j>>1)&&(focus===null||isF(i>>1))).map(i=>[i,0n]),witness:Array(2*N).fill(0n)}));
   return {bound:bytes({status:"complete",N,R,focus,history,records:rows}),anchors:rows.length}
  }
  return {U:size(null),S:size(F),checks};
 }
 function features(c,cap,root,e,state){
  let b=lower(root,e,state),n=e.batch.length,x=c.features(root,e,state);
  return {x:x.concat([Math.log2(cap),state.cache?bytes({status:state.cache.status,N:state.cache.N,R:state.cache.R,focus:state.cache.focus,history:state.cache.history,records:state.cache.records}):0,n*512/cap,b.U.bound,b.S.bound,b.U.bound/cap,b.S.bound/cap,b.U.anchors,b.S.anchors]),bound:b}
 }
 function train(roots){
  let rows=[],stats={checks:0,work:0,nodes:0,labels:0,build_labels:0,admitted:0,rejected:0,bound_false_reject:0};
  for(let cap of caps){let c=C(G,S,{cacheCap:cap});
   for(let root of roots){let state=init(),rand=rng(root.seed^cap^0x326a91);
    for(let e of root.epochs){
     const f=features(c,cap,root,e,state),out=A.map(a=>c.execute(root,e,state,a));
     const y=out.map(o=>Math.log1p(o.work.work)).concat([2,3].map(i=>Math.log1p(out[i].work.peak_candidate_bytes)));
     rows.push({x:f.x,y});stats.checks+=f.bound.checks;
     for(let i=0;i<4;i++){let w=out[i].work;stats.work+=w.work;stats.nodes+=w.nodes;stats.labels++;if(i>=2){stats.build_labels++;let a=A[i];if(w.build_failures)stats.rejected++;else{stats.admitted++;ck(f.bound[a].bound<=w.peak_candidate_bytes&&f.bound[a].bound<=cap,"bound false reject")}}}
     state=out[rand(4)].next;
    }
   }
  }
  let d=rows[0].x.length,m=d+1,mu=Array(d).fill(0),sd=Array(d).fill(0);
  for(let r of rows)r.x.forEach((v,i)=>mu[i]+=v/rows.length);
  for(let r of rows)r.x.forEach((v,i)=>sd[i]+=(v-mu[i])**2/rows.length);
  sd=sd.map(v=>Math.sqrt(v)>1e-9?Math.sqrt(v):1);
  const vec=x=>[1,...x.map((v,i)=>(v-mu[i])/sd[i])],gram=Array.from({length:m},()=>Array(m).fill(0)),rhs=Array.from({length:6},()=>Array(m).fill(0));
  for(let r of rows){let v=vec(r.x);for(let i=0;i<m;i++){for(let j=0;j<m;j++)gram[i][j]+=v[i]*v[j];for(let k=0;k<6;k++)rhs[k][i]+=v[i]*r.y[k]}}
  for(let i=1;i<m;i++)gram[i][i]+=lambda;
  function solve(b){let M=gram.map((r,i)=>r.concat(b[i]));for(let i=0;i<m;i++){
   let j=i;for(let k=i+1;k<m;k++)if(Math.abs(M[k][i])>Math.abs(M[j][i]))j=k;
   [M[i],M[j]]=[M[j],M[i]];let p=M[i][i];ck(Math.abs(p)>1e-10,"fit singular");M[i]=M[i].map(x=>x/p);
   for(let k=0;k<m;k++)if(k!==i){let q=M[k][i];M[k]=M[k].map((v,j)=>v-q*M[i][j])}
  }return M.map(r=>r[m])}
  let weights=rhs.map(solve),predict=x=>{let v=vec(x);return weights.map(w=>w.reduce((a,b,i)=>a+b*v[i],0))};
  let rmse=Array(6).fill(0);for(let r of rows)predict(r.x).forEach((v,i)=>rmse[i]+=(v-r.y[i])**2/rows.length);
  return {predict,model:{features:d,weights,mu,sd,lambda,parameters:6*m,rmse:rmse.map(Math.sqrt)},rows:rows.length,stats};
 }
 function run(c,root,cap,arm,fit){
  let state=init(),stats={work:0,nodes:0,correct:0,requests:0,build_failures:0,builds:0,repairs:0,peak_bytes:0,precheck_labels:0,macs:0,hard_skips:0,size_skips:0,attempts:0,actions:{P:0,T:0,U:0,S:0}},epochs=[];
  for(let e of root.epochs){
   let action,out,f=null,pred=null;
   if(arm==="point")action="P";
   else if(arm==="transport")action=state.cache?"T":"U";
   else if(arm==="universal")action="U";
   else if(arm==="scoped")action="S";
   else if(arm==="cap_band")action=cap<=512?"P":cap<=1024?"S":state.cache?"T":"U";
   else if(arm==="myopic"){let opts=A.map(a=>c.execute(root,e,state,a));let i=opts.reduce((best,v,j)=>v.work.work<opts[best].work.work?j:best,0);action=A[i];out=opts[i]}
   else{
    ck(["cost_only","hard_gate","size_gate"].includes(arm),"arm");
    f=features(c,cap,root,e,state);stats.precheck_labels+=f.bound.checks;
    pred=fit.predict(f.x);stats.macs+=6*(fit.model.features+1); // predict computes all six heads in every fitted arm
    let valid=[0,1];for(let i of [2,3]){
     let a=A[i];if(arm!=="cost_only"&&f.bound[a].bound>cap){stats.hard_skips++;continue}
     if(arm==="size_gate"&&Math.expm1(pred[i+2])>cap){stats.size_skips++;continue}valid.push(i)
    }let i=valid.reduce((b,j)=>pred[j]<pred[b]?j:b,valid[0]);action=A[i]
   }
   if(!out)out=c.execute(root,e,state,action);
   let w=out.work;ck(w.correct===w.requests&&w.cache_bytes<=cap,"exact gated decision/cap");state=out.next;
   for(let k of ["work","nodes","correct","requests","build_failures","builds","repairs"])stats[k]+=w[k];
   stats.peak_bytes=Math.max(stats.peak_bytes,w.cache_bytes);stats.actions[action]++;if(action==="U"||action==="S")stats.attempts++;
   epochs.push({action,work:w.work,failed:w.build_failures,bytes:w.cache_bytes,candidate_bytes:w.peak_candidate_bytes,...(f?{bounds:[f.bound.U.bound,f.bound.S.bound],predicted_bytes:pred.slice(4).map(Math.expm1)}:{})})
  }return {seed:root.seed,kind:root.kind,cap,arm,...stats,epochs};
 }
 // Independent gate audit over the frozen training-behavior states on new
 // development roots; all actions evaluated for this diagnostic only.
 function audit(c,roots,cap,fit){
  let s={states:0,builds:0,admitted:0,rejected:0,hard_reject:0,hard_false_reject:0,size_reject:0,size_false_reject:0,size_false_admit:0,gate_reject:0,gate_false_reject:0,gate_false_admit:0,gate_avoided_failed_builds:0,cap_bound_checks:0,mae_bytes:0};
  for(let root of roots){let state=init(),rand=rng(root.seed^cap^0x326a91);
   for(let e of root.epochs){let f=features(c,cap,root,e,state),p=fit.predict(f.x),out=A.map(a=>c.execute(root,e,state,a));s.states++;s.cap_bound_checks+=f.bound.checks;
    for(let i of [2,3]){let w=out[i].work,admit=!w.build_failures,hard=f.bound[A[i]].bound>cap,estimate=Math.expm1(p[i+2]),size=estimate>cap,gate=hard||size;s.builds++;s[admit?"admitted":"rejected"]++;s.mae_bytes+=Math.abs(estimate-w.peak_candidate_bytes);
     if(hard){s.hard_reject++;if(admit)s.hard_false_reject++}
     if(size){s.size_reject++;if(admit)s.size_false_reject++}else if(!admit)s.size_false_admit++;
     if(gate){s.gate_reject++;if(admit)s.gate_false_reject++;else s.gate_avoided_failed_builds++}else if(!admit)s.gate_false_admit++;
     ck(!admit||f.bound[A[i]].bound<=w.peak_candidate_bytes,"hard lower bound incorrect");
    }state=out[rand(4)].next;
   }
  }ck(!s.hard_false_reject,"hard gate false reject");s.mae_bytes/=s.builds;return s
 }
 function campaign(){
  const base=C(G,S),trainRoots=Array.from({length:24},(_,i)=>base.makeRoot(38016000+i)),devRoots=Array.from({length:12},(_,i)=>base.makeRoot(38016100+i)),fit=train(trainRoots);
  let rows=[],audits=[],arms=["point","transport","universal","scoped","cap_band","cost_only","hard_gate","size_gate","myopic"];
  for(let cap of caps){let c=C(G,S,{cacheCap:cap});audits.push({cap,...audit(c,devRoots,cap,fit)});for(let arm of arms)for(let root of devRoots)rows.push(run(c,root,cap,arm,fit))}
  let summary=[];for(let cap of caps)for(let arm of arms){
   let r=rows.filter(x=>x.cap===cap&&x.arm===arm),s={cap,arm,roots:r.length};for(let k of ["work","nodes","correct","requests","build_failures","attempts","precheck_labels","macs","hard_skips","size_skips"])s[k]=r.reduce((a,b)=>a+b[k],0);
   s.peak_bytes=Math.max(...r.map(x=>x.peak_bytes));s.wins_vs_point=r.filter(x=>x.work<rows.find(y=>y.cap===cap&&y.seed===x.seed&&y.arm==="point").work).length;
   summary.push(s)
  }
  return {scope:"frozen public cap-aware admission engineering pilot; symbolic exact correctness, work proxy separate from feature and model overhead",model:fit.model,training:{rows:fit.rows,...fit.stats},summary,audits,rows}
 }
 return {campaign,lower};
};
const r=admission380(fastEnvelope380(),sliceBisection380(),frontierControl380).campaign();
console.log(JSON.stringify(process.argv.includes('--summary')?{scope:r.scope,model:r.model,training:r.training,summary:r.summary,audits:r.audits}:r,null,2));
