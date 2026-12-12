// EXTREMAL-18 gated saturated-horizon policy. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {horizon380} from './frontier_horizon.mjs';
import {advantage380} from './frontier_advantage.mjs';
const gatedHorizon380=function gatedHorizon380(G,S,C,Hf,Mf){
 const ck=(v,m)=>{if(!v)throw Error(m)},A=["P","T","U","S"],caps=[512,1024,2048,4096],lambda=2;
 const H=Hf(G,S,C),M=Mf(G,S,C,Hf);
 const serial=x=>JSON.stringify(x,(_,v)=>typeof v==="bigint"?String(v):v);
 const bytes=x=>serial(x).length;
 const receipt=f=>f?{status:f.status,N:f.N,R:f.R,focus:f.focus,history:f.history,records:f.records}:null;
 const init=()=>({cache:null,lastFallback:0}),stateKey=(i,s)=>serial([i,receipt(s.cache),s.lastFallback]);
 const effective=cap=>Math.min(cap,2048),minIndex=x=>x.reduce((b,v,i)=>v<x[b]?i:b,0);
 function modal(batch){
  const m=new Map();for(let r of batch){let k=r.F.join(",");if(!m.has(k))m.set(k,{F:r.F,n:0});m.get(k).n++}
  return [...m.values()].sort((a,b)=>b.n-a.n||a.F.join(",").localeCompare(b.F.join(",")))[0].F
 }
 function lower(root,e,state){
  const {N,R}=root,F=modal(e.batch),history=e.history,possible=new Set();let checks=0;
  function legal(h){for(const q of history){checks++;if(!S.compatible(h,q,q.label))return false}return true}
  for(let j=0;j<2*N;j++){let h=Array(2*N).fill(null);h[j]=-R;if(legal(h))possible.add(j)}
  if(state.cache)for(let r of state.cache.records)if(legal(r.witness))for(let j=0;j<2*N;j++)if(r.witness[j]!==null)possible.add(j);
  function size(focus){
   const isF=i=>focus!==null&&focus.includes(i);
   const records=[...possible].filter(j=>!isF(j>>1)).sort((a,b)=>a-b).map(j=>({slot:j,demand:0n,relative:Array.from({length:2*N},(_,i)=>i).filter(i=>(i>>1)!==(j>>1)&&(focus===null||isF(i>>1))).map(i=>[i,0n]),witness:Array(2*N).fill(0n)}));
   return {bound:bytes({status:"complete",N,R,focus,history,records}),anchors:records.length}
  }
  const U=size(null),S0=size(F);
  return {U,S:S0,checks,slot_charge:4*N*checks,json_units:Math.ceil(U.bound/32)+Math.ceil(S0.bound/32)}
 }
 function sizeFeatures(x,cap,b){
  const eff=effective(cap),v=x.slice();v[11]=v[11]*cap/eff;v[17]=Math.log2(eff);
  return v.concat([b.U.bound,b.S.bound,b.U.bound/eff,b.S.bound/eff,b.U.anchors,b.S.anchors])
 }
 function fitSize(rows){
  const d=rows[0].sx.length,m=d+1,mu=Array(d).fill(0),sd=Array(d).fill(0);
  for(let r of rows)r.sx.forEach((v,i)=>mu[i]+=v/rows.length);
  for(let r of rows)r.sx.forEach((v,i)=>sd[i]+=(v-mu[i])**2/rows.length);
  for(let i=0;i<d;i++)sd[i]=Math.sqrt(sd[i])>1e-9?Math.sqrt(sd[i]):1;
  const vec=x=>[1,...x.map((v,i)=>(v-mu[i])/sd[i])],gram=Array.from({length:m},()=>Array(m).fill(0)),rhs=Array.from({length:2},()=>Array(m).fill(0));
  for(let r of rows){let x=vec(r.sx),y=r.sizes.map(Math.log1p);for(let i=0;i<m;i++){for(let j=0;j<m;j++)gram[i][j]+=x[i]*x[j];for(let a=0;a<2;a++)rhs[a][i]+=x[i]*y[a]}}
  for(let i=1;i<m;i++)gram[i][i]+=lambda;
  function solve(b){let K=gram.map((r,i)=>r.concat(b[i]));for(let i=0;i<m;i++){
   let j=i;for(let k=i+1;k<m;k++)if(Math.abs(K[k][i])>Math.abs(K[j][i]))j=k;
   [K[i],K[j]]=[K[j],K[i]];let p=K[i][i];ck(Math.abs(p)>1e-10,"singular");K[i]=K[i].map(v=>v/p);
   for(let k=0;k<m;k++)if(k!==i){let q=K[k][i];K[k]=K[k].map((v,j)=>v-q*K[i][j])}
  }return K.map(r=>r[m])}
  const weights=rhs.map(solve),predict=x=>{let v=vec(x);return weights.map(w=>w.reduce((s,b,i)=>s+b*v[i],0))};
  let rmse=[0,0];for(let r of rows)predict(r.sx).forEach((v,i)=>rmse[i]+=(v-Math.log1p(r.sizes[i]))**2/rows.length);
  return {predict,model:{features:d,parameters:2*m,weights,mu,sd,lambda,rmse:rmse.map(Math.sqrt)}}
 }
 function train(roots,{packets=false}={}){
  let rows=[],exports=[],stats={roots:roots.length,cap_roots:0,states:0,transitions:0,work:0,nodes:0,failed:0,requests:0,correct:0,sequence_leaves:0,lower_checks:0,size_labels:0,hard_false_reject:0};
  for(let cap of caps){let c=C(G,S,{cacheCap:cap});for(let root of roots){
   let d=H.teacher(c,root,cap);stats.cap_roots++;
   for(let k of ["states","transitions","work","nodes","failed","requests","correct","sequence_leaves"])stats[k]+=d.stats[k];
   for(let s of d.states){
    let e=root.epochs[s.i],b=lower(root,e,s.state),row={x:s.x,cap,Q:s.edges.map(e=>e.total),immediate:s.edges.map(e=>e.immediate),sizes:[2,3].map(i=>s.edges[i].work.peak_candidate_bytes),sx:sizeFeatures(s.x,cap,b)};
    stats.lower_checks+=b.checks;stats.size_labels+=2;
    for(let i of [2,3])if(!s.edges[i].work.build_failures)ck(b[A[i]].bound<=row.sizes[i-2]&&b[A[i]].bound<=cap,"false lower bound");
    rows.push(row);
    if(packets)exports.push({schema:"family380.gated_horizon.public.v1",family:"EXTREMAL-18",split:"public_training",world_id:"gated-horizon-"+root.seed,cap,epoch:s.i,task:"Predict resource action cost and candidate cache admission from public current state; offline continuation costs use the realized future.",input:{N:root.N,R:root.R,history:e.history,requests:e.batch.map(r=>({query:r.q,focus:r.F})),prior_batches:root.epochs.slice(0,s.i).map(e=>e.batch.map(r=>r.F)),cache:receipt(s.state.cache),last_fallback:s.state.lastFallback,remaining_epochs:root.epochs.length-s.i,cache_cap_bytes:cap,observable_features:s.x,lower_bounds:{U:b.U.bound,S:b.S.bound},known_anchors:{U:b.U.anchors,S:b.S.anchors},actions:A},answer:{clairvoyant_action:A[s.best],immediate_costs:Object.fromEntries(A.map((a,i)=>[a,row.immediate[i]])),clairvoyant_Q:Object.fromEntries(A.map((a,i)=>[a,row.Q[i]])),regret:Object.fromEntries(A.map((a,i)=>[a,row.Q[i]-s.value])),candidate_bytes:{U:row.sizes[0],S:row.sizes[1]},admitted:{U:!s.edges[2].work.build_failures,S:!s.edges[3].work.build_failures}},verification:{all_actions_exact:s.edges.every(e=>e.work.correct===e.work.requests),all_retained_caps:s.edges.every(e=>e.work.cache_bytes<=cap),bellman_value:s.value},explanation:"The lower byte bounds are exact for the receipt encoding; the actual candidate byte and work labels are obtained offline. A size prediction is advisory and actual construction must still pass exact completeness and capacity checks. The teacher observes future workload for Q labels, not the online policy."});
   }
  }}
  ck(rows.length===stats.states&&stats.transitions===4*rows.length,"training accounting");
  return {q:M.fit(rows,{id:"relative_sat",target:"relative",saturated:true}),size:fitSize(rows),stats,packets:exports}
 }
 function ordered(scores){
  let a=[0,1,2,3],comparisons=0;
  for(let i=0;i<a.length;i++){let b=i;for(let j=i+1;j<a.length;j++){comparisons++;if(scores[a[j]]<scores[a[b]]||scores[a[j]]===scores[a[b]]&&a[j]<a[b])b=j}[a[i],a[b]]=[a[b],a[i]]}
  return {a,comparisons}
 }
 function run(c,root,cap,arm,fit,d){
  let state=init(),id=d.top.id,steps=[],stats={work:0,nodes:0,correct:0,requests:0,failed:0,peak_bytes:0,regret:0,macs:0,normalization:0,compat_checks:0,slot_charge:0,json_units:0,decision_comparisons:0,gate_calls:0,size_calls:0,hard_veto:0,size_veto:0,attempts:0,actions:{P:0,T:0,U:0,S:0}};
  for(let i=0;i<root.epochs.length;i++){
   let s=d.states[id],e0=root.epochs[i];ck(stateKey(i,state)===stateKey(i,s.state),"state key");
   let a,step={};
   if(arm==="point"||arm==="guarded"&&cap<=512)a=0;
   else if(arm==="transport")a=state.cache?1:2;
   else if(arm==="scoped")a=3;
   else if(arm==="cap_band")a=cap<=512?0:cap<=1024?3:state.cache?1:2;
   else if(arm==="myopic")a=s.myopic;
   else if(arm==="DP")a=s.best;
   else{
    ck(["ungated","hard","size","guarded"].includes(arm),"arm");
    const x=H.features(c,root,i,state,cap),scores=fit.q.score(x,cap);
    stats.macs+=fit.q.model.parameters;stats.normalization+=2*fit.q.model.features;
    if(arm==="ungated"){a=minIndex(scores);stats.decision_comparisons+=3}
    else{
     let rank=ordered(scores),b=null,pred=null;stats.decision_comparisons+=rank.comparisons;
     for(let j of rank.a){
      if(j<2){a=j;break}
      if(!b){b=lower(root,e0,state);stats.gate_calls++;stats.compat_checks+=b.checks;stats.slot_charge+=b.slot_charge;stats.json_units+=b.json_units}
      if(b[A[j]].bound>effective(cap)){stats.hard_veto++;continue}
      if(arm!=="hard"){
       if(!pred){pred=fit.size.predict(sizeFeatures(x,cap,b));stats.size_calls++;stats.macs+=fit.size.model.parameters;stats.normalization+=2*fit.size.model.features}
       if(Math.expm1(pred[j-2])>effective(cap)){stats.size_veto++;continue}
      }
      a=j;break
     }
     if(b)step.bounds=[b.U.bound,b.S.bound];if(pred)step.estimated_bytes=pred.map(Math.expm1)
    }
   }
   ck(a!==undefined,"no action");
   let e=s.edges[a],o=c.execute(root,e0,state,A[a]),w=o.work;ck(w.work===e.immediate&&w.correct===w.requests&&w.cache_bytes<=cap,"replay");
   for(let k of ["work","nodes","correct","requests"])stats[k]+=w[k];
   stats.failed+=w.build_failures;stats.peak_bytes=Math.max(stats.peak_bytes,w.cache_bytes);stats.regret+=e.total-s.value;stats.actions[A[a]]++;if(a>=2)stats.attempts++;
   steps.push({...step,action:A[a],work:w.work,failed:w.build_failures,regret:e.total-s.value});state=o.next;id=e.next;
  }
  ck(stats.regret===stats.work-d.top.value,"regret");if(arm==="DP")ck(stats.regret===0,"DP");
  stats.counted_overhead=stats.macs+stats.normalization+stats.slot_charge+stats.json_units+stats.decision_comparisons;
  stats.augmented=stats.work+stats.counted_overhead;
  return {seed:root.seed,kind:root.kind,cap,arm,...stats,sequence:steps.map(s=>s.action).join(""),steps}
 }
 function gateAudit(c,root,cap,fit,d){
  let s0={states:0,candidates:0,admitted:0,failed:0,hard_veto:0,hard_false_reject:0,hard_false_reject_truecap:0,combined_veto:0,combined_false_reject:0,combined_missed_failures:0,combined_avoided_failures:0,lower_checks:0,abs_byte_error:0};
  for(let s of d.states){
   let b=lower(root,root.epochs[s.i],s.state),pred=fit.size.predict(sizeFeatures(s.x,cap,b));s0.states++;s0.lower_checks+=b.checks;
   for(let j of [2,3]){
    let w=s.edges[j].work,admit=!w.build_failures,h=b[A[j]].bound>effective(cap),g=h||Math.expm1(pred[j-2])>effective(cap);
    s0.candidates++;s0[admit?"admitted":"failed"]++;s0.abs_byte_error+=Math.abs(Math.expm1(pred[j-2])-w.peak_candidate_bytes);
    if(admit){ck(b[A[j]].bound<=w.peak_candidate_bytes,"bound exceeds admitted receipt");if(b[A[j]].bound>cap)s0.hard_false_reject_truecap++}
    if(h){s0.hard_veto++;if(admit)s0.hard_false_reject++}
    if(g){s0.combined_veto++;s0[admit?"combined_false_reject":"combined_avoided_failures"]++}else if(!admit)s0.combined_missed_failures++
   }
  }
  ck(s0.hard_false_reject_truecap===0,"hard true cap bound");
  return s0
 }
 function signature(d){
  return serial(d.states.map(s=>({key:stateKey(s.i,s.state),edges:s.edges.map(e=>({a:e.a,work:e.immediate,failed:e.work.build_failures,bytes:e.work.cache_bytes,candidate:e.work.peak_candidate_bytes,next:e.next===-1?null:stateKey(d.states[e.next].i,d.states[e.next].state)}))})).sort((a,b)=>a.key.localeCompare(b.key)))
 }
 function campaign({exportPackets=false,onlyTrain=false}={}){
  const base=C(G,S),trainRoots=Array.from({length:24},(_,i)=>base.makeRoot(38019000+i)),fit=train(trainRoots,{packets:exportPackets});
  const result={scope:"public exact gated-horizon pilot; augmented proxy charges counted overhead units by convention, not measured runtime",training:fit.stats,models:{q:fit.q.model,size:fit.size.model},...(exportPackets?{packets:fit.packets}:{})};
  if(onlyTrain)return result;
  const dev=Array.from({length:16},(_,i)=>base.makeRoot(38019100+i)),arms=["point","transport","scoped","cap_band","myopic","DP","ungated","hard","size","guarded"],rows=[],audits=[],invariance=[];let teacherWork=0;
  for(let root of dev){
   let graphs=new Map();
   for(let cap of caps){let c=C(G,S,{cacheCap:cap}),d=H.teacher(c,root,cap);graphs.set(cap,d);teacherWork+=d.stats.work;audits.push({seed:root.seed,cap,...gateAudit(c,root,cap,fit,d)});for(let arm of arms)rows.push(run(c,root,cap,arm,fit,d))}
   let equal=signature(graphs.get(2048))===signature(graphs.get(4096)),pair={};
   for(let arm of ["ungated","hard","size","guarded"]){let a=rows.find(x=>x.seed===root.seed&&x.arm===arm&&x.cap===2048),b=rows.find(x=>x.seed===root.seed&&x.arm===arm&&x.cap===4096);pair[arm]={same_sequence:a.sequence===b.sequence,delta:b.work-a.work};if(equal)ck(pair[arm].same_sequence&&pair[arm].delta===0,"nonbinding cap invariance")}
   invariance.push({seed:root.seed,equal_graphs:equal,pair});
  }
  const fields=["work","augmented","counted_overhead","nodes","correct","requests","failed","regret","macs","normalization","compat_checks","slot_charge","json_units","decision_comparisons","gate_calls","size_calls","hard_veto","size_veto","attempts"];
  let summary=[];
  for(let cap of caps)for(let arm of arms){let rs=rows.filter(r=>r.cap===cap&&r.arm===arm),s={cap,arm,roots:rs.length};for(let k of fields)s[k]=rs.reduce((a,r)=>a+r[k],0);s.peak_bytes=Math.max(...rs.map(r=>r.peak_bytes));summary.push(s)}
  result.summary=summary;result.totals=arms.map(arm=>({arm,...Object.fromEntries(fields.map(k=>[k,summary.filter(s=>s.arm===arm).reduce((a,s)=>a+s[k],0)]))}));
  result.audits=caps.map(cap=>{let rs=audits.filter(a=>a.cap===cap),s={cap};for(let k of Object.keys(rs[0]).filter(k=>k!=="cap"&&k!=="seed"))s[k]=rs.reduce((a,r)=>a+r[k],0);s.mae_bytes=s.abs_byte_error/s.candidates;return s});
  result.invariance=invariance;result.teacherWork=teacherWork;result.rows=rows;
  return result
 }
 return {campaign,lower,train}
};
export {gatedHorizon380};
import {pathToFileURL} from 'node:url';
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const M=gatedHorizon380(fastEnvelope380(),sliceBisection380(),frontierControl380,horizon380,advantage380);if(process.argv.includes('--jsonl')){const r=M.campaign({exportPackets:true,onlyTrain:true});for(const p of r.packets)console.log(JSON.stringify(p,(_,v)=>typeof v==='bigint'?String(v):v));}else{const r=M.campaign();console.log(JSON.stringify(process.argv.includes('--summary')?{scope:r.scope,training:r.training,models:r.models,summary:r.summary,totals:r.totals,audits:r.audits,invariance:r.invariance,teacherWork:r.teacherWork}:r,null,2));}}
