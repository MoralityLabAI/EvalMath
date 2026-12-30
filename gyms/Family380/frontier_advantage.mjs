// EXTREMAL-17 advantage targets and cap-invariance public pilot. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {horizon380} from './frontier_horizon.mjs';
const advantage380=function advantage380(G,S,C,Hf){
 const ck=(v,m)=>{if(!v)throw Error(m)},A=["P","T","U","S"],caps=[512,1024,2048,4096],lambda=2;
 const H=Hf(G,S,C),pairs=[];for(let i=0;i<4;i++)for(let j=i+1;j<4;j++)pairs.push([i,j]);
 const serial=x=>JSON.stringify(x,(_,v)=>typeof v==="bigint"?String(v):v);
 const receipt=f=>f?{status:f.status,N:f.N,R:f.R,focus:f.focus,history:f.history,records:f.records}:null;
 const stateKey=(i,s)=>serial([i,receipt(s.cache),s.lastFallback]);
 const init=()=>({cache:null,lastFallback:0});
 const best=x=>x.reduce((b,v,i)=>v<x[b]?i:b,0);
 function xform(x,cap,saturated){
  let v=x.slice();if(saturated){let eff=Math.min(cap,2048);v[11]=v[11]*cap/eff;v[17]=Math.log2(eff)}return v
 }
 const specs=[
  {id:"immediate",target:"immediate"},
  {id:"raw_Q",target:"raw_Q"},
  {id:"centered_log",target:"centered_log"},
  {id:"relative",target:"relative"},
  {id:"absolute",target:"absolute"},
  {id:"pairwise",target:"pairwise"},
  {id:"relative_sat",target:"relative",saturated:true},
  {id:"pairwise_sat",target:"pairwise",saturated:true}
 ];
 function labels(r,target){
  const v=Math.min(...r.Q),q=r.Q;
  if(target==="immediate")return r.immediate.map(Math.log1p);
  if(target==="raw_Q")return q.map(Math.log1p);
  if(target==="centered_log")return q.map(x=>Math.log1p(x)-Math.log1p(v));
  if(target==="relative")return q.map(x=>Math.asinh((x-v)/(1+v)));
  if(target==="absolute")return q.map(x=>Math.sqrt(x-v));
  if(target==="pairwise")return pairs.map(([i,j])=>Math.asinh((q[i]-q[j])/(1+v)));
  throw Error("target")
 }
 function fit(rows,spec){
  let xs=rows.map(r=>xform(r.x,r.cap,spec.saturated)),ys=rows.map(r=>labels(r,spec.target));
  const d=xs[0].length,m=d+1,h=ys[0].length,mu=Array(d).fill(0),sd=Array(d).fill(0);
  for(let x of xs)x.forEach((v,i)=>mu[i]+=v/xs.length);
  for(let x of xs)x.forEach((v,i)=>sd[i]+=(v-mu[i])**2/xs.length);
  for(let i=0;i<d;i++)sd[i]=Math.sqrt(sd[i])>1e-9?Math.sqrt(sd[i]):1;
  const vec=x=>[1,...x.map((v,i)=>(v-mu[i])/sd[i])],gram=Array.from({length:m},()=>Array(m).fill(0)),rhs=Array.from({length:h},()=>Array(m).fill(0));
  for(let t=0;t<xs.length;t++){let x=vec(xs[t]);for(let i=0;i<m;i++){for(let j=0;j<m;j++)gram[i][j]+=x[i]*x[j];for(let a=0;a<h;a++)rhs[a][i]+=x[i]*ys[t][a]}}
  for(let i=1;i<m;i++)gram[i][i]+=lambda;
  function solve(b){let M=gram.map((r,i)=>r.concat(b[i]));for(let i=0;i<m;i++){let j=i;for(let k=i+1;k<m;k++)if(Math.abs(M[k][i])>Math.abs(M[j][i]))j=k;[M[i],M[j]]=[M[j],M[i]];let p=M[i][i];ck(Math.abs(p)>1e-10,"singular");M[i]=M[i].map(v=>v/p);for(let k=0;k<m;k++)if(k!==i){let q=M[k][i];M[k]=M[k].map((v,j)=>v-q*M[i][j])}}return M.map(r=>r[m])}
  let weights=rhs.map(solve);
  const raw=(x,cap)=>{let v=vec(xform(x,cap,spec.saturated));return weights.map(w=>w.reduce((s,b,i)=>s+b*v[i],0))};
  const score=(x,cap)=>{let v=raw(x,cap);if(spec.target!=="pairwise")return v;let p=Array(4).fill(0);pairs.forEach(([i,j],k)=>{p[i]+=v[k];p[j]-=v[k]});return p};
  const err=rows.reduce((s,r,i)=>s+raw(r.x,r.cap).reduce((a,v,j)=>a+(v-ys[i][j])**2,0),0)/(rows.length*h);
  return {raw,score,model:{...spec,features:d,heads:h,parameters:h*m,lambda,weights,mu,sd,training_rmse:Math.sqrt(err)}}
 }
 function collect(roots,{packets=false}={}){
  let rows=[],exports=[],stats={roots:roots.length,cap_roots:0,states:0,transitions:0,work:0,nodes:0,failed:0,requests:0,correct:0,sequence_leaves:0,strict_delayed:0};
  for(let cap of caps){let c=C(G,S,{cacheCap:cap});for(let root of roots){
   let d=H.teacher(c,root,cap);stats.cap_roots++;for(let k of ["states","transitions","work","nodes","failed","requests","correct","sequence_leaves"])stats[k]+=d.stats[k];
   for(let s of d.states){
    let row={x:s.x,cap,immediate:s.edges.map(e=>e.immediate),Q:s.edges.map(e=>e.total)};rows.push(row);
    const V=s.value,regret=row.Q.map(v=>v-V);ck(V===Math.min(...row.Q)&&regret.every(v=>v>=0),"regret label");
    if(row.immediate[s.best]>row.immediate[s.myopic])stats.strict_delayed++;
    if(packets){let e=root.epochs[s.i];exports.push({schema:"family380.frontier_advantage.public.v1",family:"EXTREMAL-17",split:"public_training",world_id:"frontier-advantage-"+root.seed,cap,epoch:s.i,task:"Choose the resource action with the lowest expected regret given the observable current state. Offline labels use the realized future workload.",input:{N:root.N,R:root.R,remaining_epochs:root.epochs.length-s.i,history:e.history,requests:e.batch.map(r=>({query:r.q,focus:r.F})),prior_batches:root.epochs.slice(0,s.i).map(e=>e.batch.map(r=>r.F)),cache:receipt(s.state.cache),last_fallback:s.state.lastFallback,cache_cap_bytes:cap,observable_features:s.x,actions:A},answer:{action:A[s.best],immediate_costs:Object.fromEntries(A.map((a,i)=>[a,row.immediate[i]])),clairvoyant_Q:Object.fromEntries(A.map((a,i)=>[a,row.Q[i]])),regret:Object.fromEntries(A.map((a,i)=>[a,regret[i]])),relative_regret_denominator:1+V,pairwise_cost_gaps:pairs.map(([i,j])=>({actions:[A[i],A[j]],gap:row.Q[i]-row.Q[j]})),ties:A.filter((a,i)=>regret[i]===0)},verification:{bellman_value:V,all_actions_exact:s.edges.every(e=>e.work.correct===e.work.requests),all_retained_caps:s.edges.every(e=>e.work.cache_bytes<=cap)},explanation:"Regret is exact realized-future action cost minus the best feasible action cost. The teacher can see the future; no future requests are available to the online student. The action may be suboptimal on a different continuation."})}
   }
  }}
  ck(rows.length===stats.states&&4*rows.length===stats.transitions,"row accounting");
  return {rows,packets:exports,stats}
 }
 function run(c,root,cap,arm,models,d){
  let state=init(),id=d.top.id,stats={work:0,nodes:0,correct:0,requests:0,failed:0,peak_bytes:0,macs:0,pair_adds:0,regret:0,actions:{P:0,T:0,U:0,S:0}},steps=[];
  for(let i=0;i<root.epochs.length;i++){
   let s=d.states[id];ck(stateKey(i,state)===stateKey(i,s.state),"state key");let a;
   if(arm==="point")a=0;
   else if(arm==="transport")a=state.cache?1:2;
   else if(arm==="scoped")a=3;
   else if(arm==="cap_band")a=cap<=512?0:cap<=1024?3:state.cache?1:2;
   else if(arm==="myopic")a=s.myopic;
   else if(arm==="DP")a=s.best;
   else{
    let f=models[arm],x=H.features(c,root,i,state,cap);
    a=best(f.score(x,cap));stats.macs+=f.model.parameters;if(f.model.target==="pairwise")stats.pair_adds+=12
   }
   let e=s.edges[a],o=c.execute(root,root.epochs[i],state,A[a]),w=o.work;
   ck(w.work===e.immediate&&w.correct===w.requests&&w.cache_bytes<=cap,"selected action replay");
   stats.work+=w.work;stats.nodes+=w.nodes;stats.correct+=w.correct;stats.requests+=w.requests;stats.failed+=w.build_failures;stats.peak_bytes=Math.max(stats.peak_bytes,w.cache_bytes);stats.regret+=e.total-s.value;stats.actions[A[a]]++;
   steps.push({action:A[a],work:w.work,regret:e.total-s.value,failed:w.build_failures});state=o.next;id=e.next;
  }
  ck(stats.regret===stats.work-d.top.value,"telescoping regret");if(arm==="DP")ck(stats.regret===0,"DP regret");
  return {seed:root.seed,kind:root.kind,cap,arm,...stats,sequence:steps.map(s=>s.action).join(""),steps}
 }
 function graphSignature(d){
  let rows=d.states.map(s=>({key:stateKey(s.i,s.state),edges:s.edges.map(e=>({a:e.a,immediate:e.immediate,failed:e.work.build_failures,bytes:e.work.cache_bytes,next:e.next===-1?null:stateKey(d.states[e.next].i,d.states[e.next].state)}))}));
  return serial(rows.sort((a,b)=>a.key.localeCompare(b.key)))
 }
 function campaign({exportPackets=false,onlyTrain=false}={}){
  let base=C(G,S),trainRoots=Array.from({length:24},(_,i)=>base.makeRoot(38018000+i)),train=collect(trainRoots,{packets:exportPackets});
  let models=Object.fromEntries(specs.map(s=>[s.id,fit(train.rows,s)]));
  let nullChecks=0,maxNullError=0;
  function checkNull(x,cap){
   let a=models.raw_Q.score(x,cap),b=models.centered_log.score(x,cap);
   for(let i=1;i<4;i++){let err=Math.abs((a[i]-a[0])-(b[i]-b[0]));maxNullError=Math.max(maxNullError,err);ck(err<1e-8,"centered log linear equivalence");nullChecks++}
  }
  for(let r of train.rows)checkNull(r.x,r.cap);
  let out={scope:"public advantage target and cap-saturation engineering pilot; exact clairvoyant costs; no neural or measured runtime claim",training:train.stats,models:specs.map(s=>models[s.id].model),nullControl:{checks:nullChecks,maxScoreDifferenceError:maxNullError},...(exportPackets?{packets:train.packets}:{})};
  if(onlyTrain)return out;
  let dev=Array.from({length:16},(_,i)=>base.makeRoot(38018100+i)),arms=["point","transport","scoped","cap_band","myopic","DP",...specs.map(s=>s.id)],rows=[],teachers=[],invariance=[];
  for(let root of dev){
   let graphs=new Map();
   for(let cap of caps){let c=C(G,S,{cacheCap:cap}),d=H.teacher(c,root,cap);graphs.set(cap,d);
    teachers.push({seed:root.seed,cap,...d.stats});
    for(let s of d.states)checkNull(s.x,cap);
    for(let arm of arms)rows.push(run(c,root,cap,arm,models,d));
   }
   let same=graphSignature(graphs.get(2048))===graphSignature(graphs.get(4096));
   let pair=Object.fromEntries(specs.map(({id})=>{let a=rows.find(r=>r.seed===root.seed&&r.arm===id&&r.cap===2048),b=rows.find(r=>r.seed===root.seed&&r.arm===id&&r.cap===4096);return [id,{same_sequence:a.sequence===b.sequence,delta:b.work-a.work}]}));
   if(same)for(let id of ["relative_sat","pairwise_sat"])ck(pair[id].same_sequence&&pair[id].delta===0,"saturation invariant on equal transition graphs");
   invariance.push({seed:root.seed,kind:root.kind,equal_graphs:same,teacher_equal:graphs.get(2048).top.value===graphs.get(4096).top.value,pair});
  }
  let summary=[];for(let cap of caps)for(let arm of arms){
   let r=rows.filter(v=>v.cap===cap&&v.arm===arm),s={cap,arm,roots:r.length};
   for(let k of ["work","nodes","correct","requests","failed","macs","pair_adds","regret"])s[k]=r.reduce((a,b)=>a+b[k],0);
   s.peak_bytes=Math.max(...r.map(x=>x.peak_bytes));s.actions=Object.fromEntries(A.map(a=>[a,r.reduce((v,x)=>v+x.actions[a],0)]));summary.push(s)
  }
  let totals=arms.map(arm=>({arm,...Object.fromEntries(["work","regret","failed","correct","requests","macs","pair_adds"].map(k=>[k,summary.filter(x=>x.arm===arm).reduce((s,x)=>s+x[k],0)]))}));
  out.nullControl={checks:nullChecks,maxScoreDifferenceError:maxNullError,actionSequenceMismatches:rows.filter(r=>r.arm==="raw_Q"&&r.sequence!==rows.find(x=>x.seed===r.seed&&x.cap===r.cap&&x.arm==="centered_log").sequence).length};
  out.summary=summary;out.totals=totals;out.teachers=teachers;out.rows=rows;out.invariance=invariance;return out
 }
 return {campaign,collect,fit};
};
export {advantage380};
import {pathToFileURL} from 'node:url';
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const M=advantage380(fastEnvelope380(),sliceBisection380(),frontierControl380,horizon380);if(process.argv.includes('--jsonl')){const r=M.campaign({exportPackets:true,onlyTrain:true});for(const p of r.packets)console.log(JSON.stringify(p,(_,v)=>typeof v==='bigint'?String(v):v));}else{const r=M.campaign();console.log(JSON.stringify(process.argv.includes('--summary')?{scope:r.scope,training:r.training,models:r.models,nullControl:r.nullControl,summary:r.summary,totals:r.totals,invariance:r.invariance}:r,null,2));}}
