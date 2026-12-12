// EXTREMAL-16 finite-horizon exact teacher and fitted public pilot. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
const horizon380=function horizon380(G,S,C){
 const ck=(v,m)=>{if(!v)throw Error(m)},A=["P","T","U","S"],caps=[512,1024,2048,4096],lambda=2;
 const serial=x=>JSON.stringify(x,(_,v)=>typeof v==="bigint"?String(v):v);
 const receipt=f=>f?{status:f.status,N:f.N,R:f.R,focus:f.focus,history:f.history,records:f.records}:null;
 const init=()=>({cache:null,lastFallback:0}),key=(i,s)=>serial([i,receipt(s.cache),s.lastFallback]);
 function summary(batch){let m=new Map();for(const r of batch){let k=r.F.join(",");m.set(k,(m.get(k)??0)+1)}
 return {size:batch.length,m,modal:[...m].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))[0][0]}}
 function features(c,root,i,state,cap){
  const e=root.epochs[i],now=summary(e.batch),old=i?summary(root.epochs[i-1].batch):null,remaining=root.epochs.length-i;
  let overlap=old?[...now.m].reduce((a,[k,v])=>a+Math.min(v/now.size,(old.m.get(k)??0)/old.size),0):0;
  return c.features(root,e,state).concat([Math.log2(cap),remaining,old?.size??0,overlap,Number(old!==null&&old.modal===now.modal),remaining*now.size,remaining*(state.cache?e.history.length-state.cache.history.length:0),remaining*Number(!state.cache)])
 }
 function teacher(c,root,cap){
  const T=root.epochs.length,memo=new Map(),states=[],stats={transitions:0,work:0,nodes:0,failed:0,requests:0,correct:0,max_retained:0,merged:0};
  function go(i,s){
   if(i===T)return {value:0,id:-1};
   let k=key(i,s);if(memo.has(k)){stats.merged++;return memo.get(k)}
   let r={id:states.length,i,state:s,x:features(c,root,i,s,cap),edges:[]};states.push(r);memo.set(k,r);
   for(let a of A){
    const o=c.execute(root,root.epochs[i],s,a),w=o.work;
    ck(w.correct===w.requests&&w.cache_bytes<=cap,"invalid transition");
    stats.transitions++;stats.work+=w.work;stats.nodes+=w.nodes;stats.failed+=w.build_failures;stats.requests+=w.requests;stats.correct+=w.correct;stats.max_retained=Math.max(stats.max_retained,w.cache_bytes);
    let next=go(i+1,o.next);r.edges.push({a,immediate:w.work,total:w.work+next.value,next:next.id,work:w});
   }
   r.best=r.edges.reduce((b,e,j)=>e.total<r.edges[b].total?j:b,0);r.value=r.edges[r.best].total;
   r.myopic=r.edges.reduce((b,e,j)=>e.immediate<r.edges[b].immediate?j:b,0);
   ck(r.edges.every(e=>Number.isSafeInteger(e.total)&&e.total>=e.immediate),"cost");return r
  }
  const top=go(0,init());
  // Enumerate every action sequence on the executed transition DAG,
  // independently of DP values. Re-execute the winning trajectory.
  let leaves=0,optimal=Infinity,paths=0;
  function enumerate(id,cost){if(id===-1){leaves++;if(cost<optimal){optimal=cost;paths=1}else if(cost===optimal)paths++;return}
    for(let e of states[id].edges)enumerate(e.next,cost+e.immediate)}
  enumerate(top.id,0);ck(leaves===4**T&&optimal===top.value,"exhaustive Bellman parity");
  let id=top.id,state=init(),total=0,seq=[];
  while(id!==-1){let r=states[id],e=r.edges[r.best],o=c.execute(root,root.epochs[r.i],state,e.a);ck(o.work.work===e.immediate,"independent best replay");total+=o.work.work;seq.push(e.a);state=o.next;id=e.next}
  ck(total===top.value,"teacher trajectory");
  return {states,top,stats:{...stats,states:states.length,sequence_leaves:leaves,optimal_paths:paths,optimal:top.value,optimal_sequence:seq}}
 }
 function fit(rows,target){
  const d=rows[0].x.length,m=d+1,mu=Array(d).fill(0);let sd=Array(d).fill(0);
  for(let r of rows)r.x.forEach((v,i)=>mu[i]+=v/rows.length);
  for(let r of rows)r.x.forEach((v,i)=>sd[i]+=(v-mu[i])**2/rows.length);
  sd=sd.map(v=>Math.sqrt(v)>1e-9?Math.sqrt(v):1);
  const vec=x=>[1,...x.map((v,i)=>(v-mu[i])/sd[i])],gram=Array.from({length:m},()=>Array(m).fill(0)),rhs=Array.from({length:4},()=>Array(m).fill(0));
  for(let r of rows){let x=vec(r.x),y=r[target].map(Math.log1p);for(let i=0;i<m;i++){for(let j=0;j<m;j++)gram[i][j]+=x[i]*x[j];for(let a=0;a<4;a++)rhs[a][i]+=x[i]*y[a]}}
  for(let i=1;i<m;i++)gram[i][i]+=lambda;
  function solve(b){let M=gram.map((r,i)=>r.concat(b[i]));for(let i=0;i<m;i++){let j=i;for(let k=i+1;k<m;k++)if(Math.abs(M[k][i])>Math.abs(M[j][i]))j=k;[M[j],M[i]]=[M[i],M[j]];let p=M[i][i];ck(Math.abs(p)>1e-10,"singular");M[i]=M[i].map(v=>v/p);for(let k=0;k<m;k++)if(k!==i){let q=M[k][i];M[k]=M[k].map((v,j)=>v-q*M[i][j])}}return M.map(r=>r[m])}
  let weights=rhs.map(solve),predict=x=>{let v=vec(x);return weights.map(w=>w.reduce((s,b,i)=>s+b*v[i],0))};
  let mse=rows.reduce((s,r)=>s+predict(r.x).reduce((v,y,i)=>v+(y-Math.log1p(r[target][i]))**2,0),0)/(rows.length*4);
  return {predict,model:{target,features:d,parameters:4*m,lambda,weights,mu,sd,log_rmse:Math.sqrt(mse)}}
 }
 function train(roots,{exportPackets=false}={}){
  let rows=[],packets=[],stats={roots:roots.length,cap_roots:0,states:0,labels:0,transitions:0,work:0,nodes:0,failed:0,requests:0,correct:0,sequence_leaves:0,delayed_preference_states:0,strict_delayed_states:0};
  for(let cap of caps){let c=C(G,S,{cacheCap:cap});for(let root of roots){
   let d=teacher(c,root,cap);stats.cap_roots++;
   for(let k of ["states","transitions","work","nodes","failed","requests","correct","sequence_leaves"])stats[k]+=d.stats[k];
   for(let r of d.states){
    let immediate=r.edges.map(e=>e.immediate),horizon=r.edges.map(e=>e.total);
    if(r.best!==r.myopic)stats.delayed_preference_states++;
    if(immediate[r.best]>immediate[r.myopic])stats.strict_delayed_states++;
    rows.push({x:r.x,immediate,horizon});stats.labels+=4;
    if(exportPackets){let e=root.epochs[r.i];packets.push({schema:"family380.frontier_horizon.public.v1",split:"public_training",family:"EXTREMAL-16",world_id:"frontier-horizon-"+root.seed,cap,epoch:r.i,task:"Choose a resource action that minimizes remaining verification work. The reference teacher sees the realized future trajectory; its labels are clairvoyant counterfactuals.",input:{N:root.N,R:root.R,remaining_epochs:root.epochs.length-r.i,history:e.history,requests:e.batch.map(x=>({query:x.q,focus:x.F})),prior_batches:root.epochs.slice(0,r.i).map(x=>x.batch.map(q=>q.F)),cache:receipt(r.state.cache),last_fallback:r.state.lastFallback,cache_cap_bytes:cap,observable_features:r.x,actions:A},answer:{action:A[r.best],immediate_costs:Object.fromEntries(A.map((a,i)=>[a,immediate[i]])),clairvoyant_cost_to_go:Object.fromEntries(A.map((a,i)=>[a,horizon[i]])),ties:A.filter((a,i)=>horizon[i]===r.value)},verification:{all_actions_exact:r.edges.every(e=>e.work.correct===e.work.requests),all_retained_caps:r.edges.every(e=>e.work.cache_bytes<=cap),bellman_value:r.value},explanation:"Immediate costs are exact reference work units. Add the optimal continuation cost of the next exact cache state. The hindsight teacher uses future requests unavailable to the student; this is a realized trajectory label rather than a guaranteed online-optimal action."})}
   }
  }}
  ck(stats.states===rows.length&&stats.transitions===stats.labels,"training count");
  return {immediate:fit(rows,"immediate"),horizon:fit(rows,"horizon"),stats,packets}
 }
 function run(c,root,cap,arm,models,d){
  let state=init(),id=d.top.id,rows=[],stats={work:0,nodes:0,correct:0,requests:0,failed:0,peak_bytes:0,macs:0,actions:{P:0,T:0,U:0,S:0}},regret=0;
  for(let i=0;i<root.epochs.length;i++){
   let r=d.states[id];ck(key(i,state)===key(i,r.state),"trajectory key");
   let a;
   if(arm==="point")a=0;
   else if(arm==="transport")a=state.cache?1:2;
   else if(arm==="scoped")a=3;
   else if(arm==="cap_band")a=cap<=512?0:cap<=1024?3:state.cache?1:2;
   else if(arm==="myopic")a=r.myopic;
   else if(arm==="DP")a=r.best;
   else{
    let model=models[arm==="fitted_immediate"?"immediate":"horizon"],p=model.predict(features(c,root,i,state,cap));a=p.reduce((b,v,j)=>v<p[b]?j:b,0);stats.macs+=model.model.parameters
   }
   let e=r.edges[a],o=c.execute(root,root.epochs[i],state,A[a]),w=o.work;ck(w.work===e.immediate&&w.correct===w.requests&&w.cache_bytes<=cap,"execution parity");
   regret+=e.total-r.value;stats.work+=w.work;stats.nodes+=w.nodes;stats.correct+=w.correct;stats.requests+=w.requests;stats.failed+=w.build_failures;stats.peak_bytes=Math.max(stats.peak_bytes,w.cache_bytes);stats.actions[A[a]]++;
   rows.push({action:A[a],immediate:w.work,teacher_value:r.value,regret:e.total-r.value,cache_bytes:w.cache_bytes,failed:w.build_failures});
   id=e.next;state=o.next;
  }
  ck(regret===stats.work-d.top.value,"telescoping regret");if(arm==="DP")ck(regret===0,"DP optimal");
  return {seed:root.seed,kind:root.kind,cap,arm,...stats,regret,epochs:rows}
 }
 function campaign({exportPackets=false,onlyTrain=false}={}){
  const c0=C(G,S),trainRoots=Array.from({length:24},(_,i)=>c0.makeRoot(38017000+i)),model=train(trainRoots,{exportPackets});
  if(onlyTrain)return {training:model.stats,models:[model.immediate.model,model.horizon.model],packets:model.packets};
  const devRoots=Array.from({length:12},(_,i)=>c0.makeRoot(38017100+i)),arms=["point","transport","scoped","cap_band","myopic","fitted_immediate","fitted_horizon","DP"],rows=[],teachers=[];
  for(let cap of caps){let c=C(G,S,{cacheCap:cap});for(let root of devRoots){let d=teacher(c,root,cap);teachers.push({seed:root.seed,cap,...d.stats});for(let arm of arms)rows.push(run(c,root,cap,arm,model,d))}}
  let summary=[];for(let cap of caps)for(let arm of arms){
   let r=rows.filter(v=>v.cap===cap&&v.arm===arm),s={cap,arm,roots:r.length};for(let k of ["work","nodes","correct","requests","failed","macs","regret"])s[k]=r.reduce((a,b)=>a+b[k],0);s.peak_bytes=Math.max(...r.map(x=>x.peak_bytes));s.actions=Object.fromEntries(A.map(a=>[a,r.reduce((v,x)=>v+x.actions[a],0)]));summary.push(s)
  }
  return {scope:"public finite-horizon engineering pilot; clairvoyant exact DP within fixed action menu, fitted online policy with no future requests; deterministic work proxy excluding controller overhead",training:model.stats,models:[model.immediate.model,model.horizon.model],summary,teachers,rows,...(exportPackets?{packets:model.packets}:{})}
 }
 return {campaign,teacher,train,features,run};
};
export {horizon380};
import {pathToFileURL} from 'node:url';
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const H=horizon380(fastEnvelope380(),sliceBisection380(),frontierControl380);if(process.argv.includes('--jsonl')){const r=H.campaign({exportPackets:true,onlyTrain:true});for(const p of r.packets)console.log(JSON.stringify(p,(_,v)=>typeof v==='bigint'?String(v):v));}else{const r=H.campaign();console.log(JSON.stringify(process.argv.includes('--summary')?{scope:r.scope,training:r.training,models:r.models,summary:r.summary,teachers:r.teachers}:r,null,2));}}
