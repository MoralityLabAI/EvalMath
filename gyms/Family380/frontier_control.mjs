// EXTREMAL-14 public exact frontier-management pilot. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
const frontierControl380=function frontierControl380(G,S,{cacheCap=4096,crossScope=false}={}){
 const ck=(v,m)=>{if(!v)throw Error(m)},max=(a,b)=>a>b?a:b,abs=x=>x<0n?-x:x;
 const ACTIONS=["P","T","U","S"],CAP=cacheCap,NODE_CAP=3000,LAMBDA=2;
 ck(Number.isInteger(CAP)&&CAP>0,"cache cap");
 const key=F=>F.join(","),matches=(f,F)=>f.focus===null||key(f.focus)===key(F);
 const textBytes=x=>JSON.stringify(x,(_,v)=>typeof v==="bigint"?v.toString():v).length; // ASCII-only payload
 function receipt(f){return {status:f.status,N:f.N,R:f.R,focus:f.focus,history:f.history,records:f.records}}
 function rng(seed){let s=seed>>>0;return m=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return(s>>>8)%m}}
 function makeRoot(seed){
  const rnd=rng(seed),kind=["sparse","focused","mixed","shift"][seed%4],N=kind==="sparse"?2:3,R=BigInt(N===2?2:1),H=S.hs(N,R);
  // Hidden one-slot-per-coordinate hypothesis is used ONLY by environment.
  let hidden=Array(2*N).fill(null);for(let i=0;i<N;i++)hidden[2*i+rnd(2)]=BigInt(rnd(2*Number(R)+1)-Number(R));
  let trace=[],epochs=[],M=H,focus0=[rnd(N)];
  function observation(){
   let denominator=BigInt(1+rnd(3)),numerators=Array.from({length:N},()=>BigInt(rnd(8*Number(R)+1)-4*Number(R)));
   let q={numerators,denominator},opts=S.labels(N).filter(z=>S.compatible(hidden,q,z));
   ck(opts.length>0,"hidden legal reply");
   return {...q,label:opts[rnd(opts.length)]};
  }
  for(let e=0;e<3;e++){
   const q=e===2&&seed%3===0?trace.at(-1):observation();trace.push(q);M=M.filter(h=>S.compatible(h,q,q.label));ck(M.length&&M.some(h=>h.every((v,i)=>v===hidden[i])),"hidden lost");
   let batch=[],size=kind==="sparse"?2+e:kind==="focused"?12+4*e:kind==="mixed"?8+4*e:10+3*e;
   let modal=kind==="shift"?[(focus0[0]+e)%N]:focus0;
   for(let j=0;j<size;j++){
    let F;
    if(kind==="focused"||kind==="shift")F=(j%5===4)?Array.from({length:N},(_,i)=>i).filter(()=>rnd(2)):modal.slice();
    else F=Array.from({length:N},(_,i)=>i).filter(()=>rnd(2));
    let D=BigInt(1+rnd(4)),q={numerators:Array.from({length:N},()=>BigInt(rnd(8*Number(R)+1)-4*Number(R))),denominator:D};
    let b=G.dominance(N,R,trace,q,F,{nodeCap:NODE_CAP});ck(b.status!=="unknown","baseline cap");
    let expected=M.some(h=>{let d=h.map((a,j)=>a===null?null:D*a-BigInt(j&1?1:-1)*q.numerators[j>>1]),top=0n;for(let k=0;k<d.length;k++)if(d[k]!==null&&F.includes(k>>1))top=max(top,d[k]);return d.some((v,k)=>v!==null&&!F.includes(k>>1)&&v>top)});
    ck(b.status===(expected?"counterexample":"certified"),"independent explicit baseline");
    batch.push({q,F,truth:b.status,point:b.stats});
   }
   epochs.push({history:trace.slice(),batch});
  }
  return {seed,kind,N,R,epochs}
 }
 function modalScope(batch){
  const m=new Map();for(const r of batch){let k=key(r.F);if(!m.has(k))m.set(k,{F:r.F,count:0});m.get(k).count++}
  const rows=[...m.values()].sort((a,b)=>b.count-a.count||key(a.F).localeCompare(key(b.F)));
  return {F:rows[0].F,count:rows[0].count,distinct:rows.length}
 }
 const init=()=>({cache:null,lastFallback:0});
 function features(root,e,state){
  const {N,R}=root,{batch,history}=e,{F,count,distinct}=modalScope(batch),b=batch.length,c=state.cache,share=count/b,match=c?batch.filter(r=>matches(c,r.F)).length/b:0;
  let bytes=c?textBytes(receipt(c)):0,age=c?history.length-c.history.length:0;
  // Every field is observable before scoring this batch.
  return [N,Number(R.toString(2).length),history.length,b,distinct,share,F.length/N,Number(!c),Number(c?.focus===null),match,age,bytes/CAP,state.lastFallback,b*share,b*match,b*age,Number(c!==null&&matches(c,F))];
 }
 function execute(root,epoch,state,action){
  const {N,R}=root,{history,batch}=epoch,scope=modalScope(batch).F;
  let cache=state.cache;
  let w={scope_changes:0,nodes:0,relaxations:0,propagation_checks:0,anchor_relaxations:0,comparison_checks:0,suffix_checks:0,prefix_checks:0,lookup_checks:0,serialization_units:0,cache_bytes:0,peak_candidate_bytes:0,builds:0,repairs:0,build_failures:0,evictions:0,cache_uses:0,unknowns:0,fallbacks:0,point_calls:0,correct:0,requests:batch.length};
  function charge(s){for(let k of ["nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks"])w[k]+=s[k]??0}
  function point(r,fallback=false){if(fallback)w.fallbacks++;w.point_calls++;charge(r.point);return r.truth}
  if(action==="P"){if(cache)w.evictions++;cache=null}
  if(action==="U"||action==="S"){
   const F=action==="U"?null:scope,same=cache&&((F===null&&cache.focus===null)||(F!==null&&cache.focus!==null&&key(F)===key(cache.focus))),prior=cache&&(same||crossScope)?cache:null;
   if(prior&&!same)w.scope_changes++;
   if(prior){w.repairs++;w.prefix_checks+=prior.history.length*N}else w.builds++;
   let f=G.anchorFrontier(N,R,history,{focus:F,prior,nodeCap:NODE_CAP,allowScopeChange:crossScope});
   charge(f.stats);let bytes=textBytes(receipt(f));w.serialization_units+=Math.ceil(bytes/32);w.peak_candidate_bytes=bytes;
   if(f.status==="complete"&&bytes<=CAP){if(cache&&cache!==prior)w.evictions++;cache=f}
   else w.build_failures++;
  }
  if(cache)w.cache_bytes=textBytes(receipt(cache));
  ck(w.cache_bytes<=CAP,"retained cap");
  for(let r of batch){
   let z;
   if(action!=="P"&&cache&&matches(cache,r.F)){
    w.cache_uses++;
    let same=cache.history.length===history.length;
    if(!same)w.prefix_checks+=cache.history.length*N;
    let p=same?G.frontierPoint(cache,r.q,r.F):G.frontierTransport(cache,history,r.q,r.F);
    w.lookup_checks+=p.checks;w.suffix_checks+=p.suffix_checks??0;
    if(p.status==="unknown"){w.unknowns++;z=point(r,true)}else z=p.status;
   }else z=point(r,action!=="P");
   ck(z===r.truth,"controller wrong exact classification");w.correct++;
  }
  w.work=w.relaxations+w.propagation_checks+w.anchor_relaxations+2*N*(w.comparison_checks+w.suffix_checks+w.lookup_checks)+w.prefix_checks+w.serialization_units;
  return {next:{cache,lastFallback:w.fallbacks/batch.length},work:w}
 }
 function aggregate(work){
  const a={};for(const w of work)for(const k of Object.keys(w)){if(typeof w[k]!=="number")continue;if(k==="cache_bytes"||k==="peak_candidate_bytes")a[k]=Math.max(a[k]??0,w[k]);else a[k]=(a[k]??0)+w[k]}
  return a
 }
 function train(roots,{exportPackets=false}={}){
  let rows=[],labelCosts=[],packets=[];
  for(let root of roots){
   let state=init(),r=rng(root.seed^0x73b4a89);
   for(let e of root.epochs){
    let x=features(root,e,state),outs=ACTIONS.map(a=>execute(root,e,state,a));
    rows.push({seed:root.seed,x,y:outs.map(o=>Math.log1p(o.work.work))});labelCosts.push(...outs.map(o=>o.work));
    if(exportPackets){
     const costs=outs.map(o=>o.work.work),best=costs.reduce((b,v,i)=>v<costs[b]?i:b,0);
     packets.push({schema:"family380.frontier_control.public.v1",split:"public_training",family:"EXTREMAL-14",world_id:"frontier-control-"+root.seed,epoch:e.history.length,task:"Choose the cheapest current-batch resource action under the specified work proxy and retained serialized-byte cap.",input:{N:root.N,R:root.R,history:e.history,requests:e.batch.map(r=>({query:r.q,focus:r.F})),cache:state.cache?receipt(state.cache):null,cache_cap_bytes:CAP,graph_node_cap:NODE_CAP,actions:ACTIONS,observable_features:x},answer:{action:ACTIONS[best],current_batch_costs:Object.fromEntries(ACTIONS.map((a,i)=>[a,costs[i]])),ties:ACTIONS.filter((a,i)=>costs[i]===costs[best])},verification:{all_actions_exact:outs.every(o=>o.work.correct===e.batch.length),action_receipts:Object.fromEntries(ACTIONS.map((a,i)=>[a,outs[i].work]))},explanation:"Compare exact reference costs of pointwise eviction, old-frontier transport with fallback, universal construction or repair, and modal-scope construction or repair. Select the least current-batch cost; this label does not assert globally optimal future resource management."})
    }
    state=outs[r(4)].next
   }
  }
  const d=rows[0].x.length,mu=Array(d).fill(0),sd=Array(d).fill(0);
  for(let r of rows)r.x.forEach((v,i)=>mu[i]+=v/rows.length);
  for(let r of rows)r.x.forEach((v,i)=>sd[i]+=(v-mu[i])**2/rows.length);
  sd.forEach((v,i)=>sd[i]=Math.sqrt(v)>1e-9?Math.sqrt(v):1);
  const vec=x=>[1,...x.map((v,i)=>(v-mu[i])/sd[i])],m=d+1,gram=Array.from({length:m},()=>Array(m).fill(0)),rhs=Array.from({length:4},()=>Array(m).fill(0));
  for(let row of rows){let x=vec(row.x);for(let i=0;i<m;i++){for(let j=0;j<m;j++)gram[i][j]+=x[i]*x[j];for(let k=0;k<4;k++)rhs[k][i]+=x[i]*row.y[k]}}
  for(let i=1;i<m;i++)gram[i][i]+=LAMBDA;
  function solve(b){
   let A=gram.map((r,i)=>r.concat(b[i]));for(let i=0;i<m;i++){let j=i;for(let k=i+1;k<m;k++)if(Math.abs(A[k][i])>Math.abs(A[j][i]))j=k;[A[j],A[i]]=[A[i],A[j]];let p=A[i][i];ck(Math.abs(p)>1e-10,"singular regression");A[i]=A[i].map(v=>v/p);
    for(let k=0;k<m;k++)if(k!==i){let q=A[k][i];A[k]=A[k].map((v,j)=>v-q*A[i][j])}}
   return A.map(r=>r[m])
  }
  const weights=rhs.map(solve);
  const predict=x=>{let v=vec(x);return weights.map(w=>w.reduce((a,b,i)=>a+b*v[i],0))};
  const err=rows.reduce((s,r)=>s+predict(r.x).reduce((a,v,i)=>a+(v-r.y[i])**2,0),0)/(rows.length*4);
  return {model:{weights,mu,sd,lambda:LAMBDA,features:d,fit_parameters:4*m,normalization_values:2*d,train_log_rmse:Math.sqrt(err)},predict,rows:rows.length,labels:rows.length*4,labelCost:aggregate(labelCosts),packets}
 }
 function run(root,arm,fit){
  let state=init(),rows=[],actions={P:0,T:0,U:0,S:0},controllerPredictions=0,controllerMACs=0;
  for(let e of root.epochs){
   let action,out,diag=null;
   if(arm==="point")action="P";
   else if(arm==="transport")action=state.cache?"T":"U";
   else if(arm==="universal")action="U";
   else if(arm==="scoped")action="S";
   else if(arm==="heuristic"){
    let {count}=modalScope(e.batch),b=e.batch.length;
    if(b<=4)action=state.cache?"T":"P";else if(b>=8&&count/b>=0.8)action="S";else if(b>=10)action="U";else action=state.cache?"T":"P"
   }else if(arm==="fitted"){
    const pred=fit.predict(features(root,e,state));let i=pred.reduce((best,v,j)=>v<pred[best]?j:best,0);action=ACTIONS[i];controllerPredictions++;controllerMACs+=4*(fit.model.features+1)
   }else if(arm==="myopic"){
    let outs=ACTIONS.map(a=>execute(root,e,state,a));let i=outs.reduce((b,x,j)=>x.work.work<outs[b].work.work?j:b,0);action=ACTIONS[i];out=outs[i];diag=outs.map(o=>o.work.work)
   }else throw Error("arm");
   if(!out)out=execute(root,e,state,action);state=out.next;actions[action]++;rows.push({action,...out.work,...(diag?{myopic_costs:diag}:{})})
  }
  return {seed:root.seed,kind:root.kind,arm,actions,controllerPredictions,controllerMACs,...aggregate(rows),epochs:rows}
 }
 function campaign(){
  const trainRoots=Array.from({length:24},(_,i)=>makeRoot(38014000+i)),devRoots=Array.from({length:12},(_,i)=>makeRoot(38014100+i));
  let fit=train(trainRoots),arms=["point","transport","universal","scoped","heuristic","fitted","myopic"],results=[];
  for(let r of devRoots)for(let arm of arms)results.push(run(r,arm,fit));
  const summary=arms.map(arm=>{
   let rows=results.filter(r=>r.arm===arm),a=aggregate(rows.map(({epochs,seed,kind,arm,actions,controllerPredictions,controllerMACs,...work})=>work));
   let byKind=["sparse","focused","mixed","shift"].map(kind=>{let s=rows.filter(r=>r.kind===kind);return {kind,roots:s.length,work:s.reduce((a,r)=>a+r.work,0),correct:s.reduce((a,r)=>a+r.correct,0),requests:s.reduce((a,r)=>a+r.requests,0)}});
   let actions=Object.fromEntries(ACTIONS.map(k=>[k,rows.reduce((a,r)=>a+r.actions[k],0)]));
   let point=results.filter(r=>r.arm==="point"),wins=rows.filter(r=>r.work<point.find(p=>p.seed===r.seed).work).length,ties=rows.filter(r=>r.work===point.find(p=>p.seed===r.seed).work).length;
   return {arm,...a,actions,roots:rows.length,wins_vs_point:wins,ties_vs_point:ties,controllerPredictions:rows.reduce((a,r)=>a+r.controllerPredictions,0),controllerMACs:rows.reduce((a,r)=>a+r.controllerMACs,0),byKind}
  });
  return {scope:"public development-only learned controller; exact decisions, deterministic operation proxy and serialized payload bytes; no resident memory, timing, or mechanism claim",settings:{ACTIONS,CAP,NODE_CAP,LAMBDA,crossScope,trainSeeds:[38014000,38014023],devSeeds:[38014100,38014111]},training:{model:fit.model,rows:fit.rows,labels:fit.labels,labelCost:fit.labelCost},summary,results}
 }
 return {campaign,makeRoot,execute,features,train,run};
};
export {frontierControl380};
import {pathToFileURL} from 'node:url';
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const c=frontierControl380(fastEnvelope380(),sliceBisection380());
 if(process.argv.includes('--jsonl')){
  const roots=Array.from({length:24},(_,i)=>c.makeRoot(38014000+i));
  const packets=c.train(roots,{exportPackets:true}).packets;
  for(const packet of packets)console.log(JSON.stringify(packet,(_,v)=>typeof v==="bigint"?v.toString():v));
 }else{
  const r=c.campaign();
  console.log(JSON.stringify(process.argv.includes('--summary')?{scope:r.scope,settings:r.settings,training:r.training,summary:r.summary}:r,null,2));
 }
}
