// Exact range-bit-sensitive reference for transcript envelope; exponential witness search in worst case.
export const fastEnvelope380=function fastEnvelope380(){
 const check=(x,m)=>{if(!x)throw Error(m)};
 const max=(a,b)=>a===null?b:b===null?a:a>b?a:b;
 const floor=(x,d)=>x>=0n?x/d:(x-d+1n)/d;
 const signed=(j,y)=>BigInt(j&1?1:-1)*BigInt(y[j>>1]);
 const label=(j,z)=>(j&1?1:-1)*z[j>>1];
 const eq=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
 const le=(a,b)=>a.every((v,i)=>v===null||(b[i]!==null&&v<=b[i]));
 const join=(a,b)=>a.map((v,i)=>max(v,b[i]));
 const serialize=x=>JSON.parse(JSON.stringify(x,(_,v)=>typeof v==="bigint"?v.toString():v));
 function queryRows(N,trace){
  return trace.map(q=>{const y=q.numerators??q.price2,z=q.label,D=BigInt(q.denominator??2);check(D>0n,"positive price denominator");
    check(y.length===N&&z.length===N&&z.every(x=>x===1||x===-1),"invalid query");
    const good=[],bad=[];for(let j=0;j<2*N;j++)(label(j,z)===1?good:bad).push(j);
    return {y:y.map(BigInt),D,good,bad};
  })
 }
 function violated(a,q){
   let t=0n;for(let j of q.good)if(a[j]!==null)t=max(t,q.D*a[j]-signed(j,q.y));
   return q.bad.some(i=>a[i]!==null&&q.D*a[i]-signed(i,q.y)>=t)
 }
 // Branch chooses one common maximum witness per query, either outside
 // or one good slot. It need only dominate every bad slot strictly; no
 // need to require it to dominate the other good slots.
 function edges(q,k,S){
  if(k===S)return q.bad.map(i=>[S,i,floor(signed(i,q.y)-1n,q.D)]);
  return q.bad.map(i=>[k,i,floor(signed(i,q.y)-signed(k,q.y)-1n,q.D)]);
 }
 function solveDiff(N,R,edgeList,stats){
   const S=2*N,V=S+1,root=S;
   // Each slot has an upper cap R and absent is bottom. Directed edge
   // j->i with weight w means a_i <= a_j + w if i is present, and
   // a_j absent forces a_i absent. Root is fixed at zero.
   const all=edgeList.concat(Array.from({length:S},(_,i)=>[root,i,R]));
   const d=Array(S).fill(R).concat(0n);
   for(let k=0;k<V-1;k++){
    let changed=false;
    for(const [j,i,w] of all){stats.relaxations++;const x=d[j]+w;if(x<d[i]){d[i]=x;changed=true}}
    if(!changed)break;
   }
   const absent=new Set();
   // Any reachable negative cycle forces every descendant absent.
   for(const [j,i,w] of all){stats.relaxations++;if(d[j]+w<d[i])absent.add(i)}
   for(let i=0;i<S;i++)if(d[i]<-R)absent.add(i);
   let changed=true;
   while(changed){changed=false;for(const [j,i] of all){stats.propagation_checks++;if(absent.has(j)&&!absent.has(i)){absent.add(i);changed=true}}}
   check(!absent.has(root),"root absent");
   const a=d.slice(0,S).map((v,i)=>absent.has(i)?null:v);
   for(const [j,i,w] of all){const ai=a[i],aj=j===root?0n:a[j];check(ai===null||aj!==null&&ai<=aj+w,"difference result infeasible")}
   stats.diff_solves++;return a;
 }
 function solve(N,R,trace,{nodeCap=100000,prune=true}={}){
   R=BigInt(R);check(Number.isInteger(N)&&N>=1&&R>=0n,"domain");
   let qs=queryRows(N,trace),S=2*N,stats={nodes:0,diff_solves:0,relaxations:0,propagation_checks:0,pruned:0,leaves:0,branches:0,max_depth:0},best=Array(S).fill(null);
   function visit(es,chosen,depth){
    if(stats.nodes>=nodeCap){const err=Error("branch cap exceeded");err.stats={...stats};throw err}stats.nodes++;
    stats.max_depth=Math.max(stats.max_depth,depth);
    let a=solveDiff(N,R,es,stats);
    if(prune&&le(a,best)){stats.pruned++;return}
    // Branch only on violated rows. Every previously selected
    // constraint has a valid witness at this upper solution.
    let j=qs.findIndex(q=>violated(a,q));
    if(j<0){best=join(best,a);stats.leaves++;return}
    check(!chosen.has(j),"selected witness violated");
    // Try good slots with largest current surplus first, then outside.
    const q=qs[j],choices=q.good.filter(k=>a[k]!==null).map(k=>({k,t:q.D*a[k]-signed(k,q.y)}));
    choices.push({k:S,t:0n});choices.sort((x,y)=>x.t>y.t?-1:x.t<y.t?1:x.k-y.k);
    let next=new Set(chosen);next.add(j);stats.branches++;
    for(const {k} of choices)visit(es.concat(edges(q,k,S)),next,depth+1)
   }
   visit([],new Set(),0);
   check(qs.every(q=>!violated(best,q)),"join of branch solutions inconsistent");
   return {a:best,stats};
 }
 // Independently enumerate *all* witnesses, irrespective of whether a
 // query is violated, to test search pruning; graph oracle shared.
 function fullWitnesses(N,R,trace,{nodeCap=100000}={}){
   R=BigInt(R);let qs=queryRows(N,trace),S=2*N,best=Array(S).fill(null);
   let stats={nodes:0,diff_solves:0,relaxations:0,propagation_checks:0};
   function go(k,es){
    if(++stats.nodes>nodeCap)throw Error("full witness cap");
    if(k===qs.length){let a=solveDiff(N,R,es,stats);check(qs.every(q=>!violated(a,q)),"witness branch inconsistent");best=join(best,a);return}
    for(const w of qs[k].good.concat(S))go(k+1,es.concat(edges(qs[k],w,S)))
   }
   go(0,[]);return {a:best,stats}
 }

 // Feasibility of a transcript with additional directed upper inequalities
 // and a required lower bound on one PRESENT slot. Search stops at its first
 // genuine witness. No lower bound is added to the graph: each branch's
 // greatest upper solution satisfies the lower bound iff any solution can.
 function findWitness(N,R,trace,{extraEdges=[],requiredSlot=null,minDemand=null,nodeCap=10000}={}){
  R=BigInt(R);const S=2*N,qs=queryRows(N,trace);
  check(Number.isInteger(N)&&N>=1&&R>=0n,"domain");
  check(requiredSlot===null||Number.isInteger(requiredSlot)&&requiredSlot>=0&&requiredSlot<S&&minDemand!==null,"required slot");
  const es0=extraEdges.map(([j,i,w])=>{check(Number.isInteger(j)&&j>=0&&j<=S&&Number.isInteger(i)&&i>=0&&i<S,"edge index");return [j,i,BigInt(w)]});
  let stats={nodes:0,diff_solves:0,relaxations:0,propagation_checks:0,pruned:0},witness=null,exhausted=false;
  function visit(es,chosen){
   if(witness||exhausted)return;
   if(stats.nodes>=nodeCap){exhausted=true;return}stats.nodes++;
   const a=solveDiff(N,R,es,stats);
   if(a.every(x=>x===null)||requiredSlot!==null&&(a[requiredSlot]===null||a[requiredSlot]<BigInt(minDemand))){stats.pruned++;return}
   const j=qs.findIndex(q=>violated(a,q));
   if(j<0){witness=a;return}
   check(!chosen.has(j),"selected witness violated");
   const q=qs[j],choices=q.good.filter(k=>a[k]!==null).map(k=>({k,t:q.D*a[k]-signed(k,q.y)}));
   choices.push({k:S,t:0n});choices.sort((x,y)=>x.t>y.t?-1:x.t<y.t?1:x.k-y.k);
   const next=new Set(chosen);next.add(j);
   for(const {k} of choices)visit(es.concat(edges(q,k,S)),next);
  }
  visit(es0,new Set());
  return {status:witness?"witness":exhausted?"unknown":"infeasible",witness,stats}
 }
 // At q, does every transcript-consistent hypothesis have its nuisance
 // surplus <= max(0, maximum focus surplus)? An empty focus tests an
 // ordinary global certificate. Each possible violating nuisance slot j
 // gives a difference graph and a required positive surplus.
 function dominance(N,R,trace,q,focus,{nodeCap=10000,envelope=null}={}){
  R=BigInt(R);const D=BigInt(q.denominator??2),y=(q.numerators??q.price2).map(BigInt),S=2*N;
  check(D>0n&&y.length===N&&Number.isInteger(N)&&N>=1&&R>=0n,"query");
  check(focus.every(i=>Number.isInteger(i)&&i>=0&&i<N)&&new Set(focus).size===focus.length,"focus");
  const F=new Set(focus),good=[],bad=[];for(let j=0;j<S;j++)(F.has(j>>1)?good:bad).push(j);
  let stats={checks:0,skips:0,nodes:0,diff_solves:0,relaxations:0,propagation_checks:0,pruned:0};
  // If provided, envelope must be a verified upper bound on all hypotheses.
  for(const j of bad){
   const lower=floor(signed(j,y),D)+1n;
   if(lower>R||envelope&&(envelope[j]===null||envelope[j]<lower)){stats.skips++;continue}
   if(stats.nodes>=nodeCap)return {status:"unknown",stats};
   const extraEdges=good.map(i=>[j,i,floor(signed(i,y)-signed(j,y)-1n,D)]);
   let r=findWitness(N,R,trace,{extraEdges,requiredSlot:j,minDemand:lower,nodeCap:nodeCap-stats.nodes});stats.checks++;
   for(let k of Object.keys(r.stats))stats[k]+=r.stats[k];
   if(r.status==="witness")return {status:"counterexample",slot:j,witness:r.witness,stats};
   if(r.status==="unknown")return {status:"unknown",stats}
  }
  return {status:"certified",stats}
 }


 // A bounded number of monotone cap sweeps. Starting cap must dominate
 // every consistent assignment (e.g. all-R or a prior verified upper cap).
 // If the resulting cap is consistent, it is exactly the greatest envelope.
 // Otherwise it remains a sound upper bound, never a terminal certificate
 // of consistency or an assertion that the search is complete.
 function capSweeps(N,R,trace,start=null,{passes=4}={}){
  R=BigInt(R);check(Number.isInteger(N)&&N>=1&&R>=0n&&Number.isInteger(passes)&&passes>=0,"domain");
  const qs=queryRows(N,trace),S=2*N;let a=start?start.slice():Array(S).fill(R);
  check(a.length===S&&a.every(v=>v===null||typeof v==="bigint"&&v>=-R&&v<=R),"cap");
  let stats={passes:0,row_checks:0,changes:0};
  for(let k=0;k<passes;k++){
   let b=a.slice();
   for(const q of qs){
    let t=0n;for(const j of q.good)if(a[j]!==null)t=max(t,q.D*a[j]-signed(j,q.y));
    for(const i of q.bad)if(a[i]!==null){stats.row_checks++;let bound=floor(t+signed(i,q.y)-1n,q.D);
      if(bound<-R)b[i]=null;else if(b[i]!==null&&bound<b[i])b[i]=bound}
   }
   stats.passes++;let n=b.filter((v,i)=>v!==a[i]).length;stats.changes+=n;a=b;if(n===0)break
  }
  return {a,exact:qs.every(q=>!violated(a,q)),stats}
 }


 // Within one witness graph, maximize nuisance anchor j, then find the
 // least support/demands necessary to keep j present at its maximal value.
 // This anchored vector maximizes a_j-a_i for every required focus slot
 // simultaneously. Absent focus slots impose no restriction.
 function anchoredMinimum(N,R,es,upper,j,stats){
  const S=2*N,root=S;check(upper[j]!==null,"absent anchor");
  const a=Array(S).fill(null);a[j]=upper[j];
  for(let pass=0;pass<=S;pass++){
   let changed=false;
   for(const [u,v,w] of es){stats.anchor_relaxations++;
    if(a[v]===null)continue;
    const need=a[v]-w;
    if(u===root){check(need<=0n,"root lower bound");continue}
    const b=need>-R?need:-R;
    if(a[u]===null||a[u]<b){check(upper[u]!==null&&b<=upper[u],"anchor exceeds upper");a[u]=b;changed=true}
   }
   if(!changed){check(a[j]===upper[j],"anchor changed");return a}
  }
  throw Error("anchored minimum failed to converge");
 }
 // Exact SAFE/UNSAFE partition of an integer numerator interval at a
 // single varying focus coordinate. Every other numerator and the common
 // positive denominator stay fixed. Returns UNKNOWN on incomplete search;
 // only a completed result may authorize caching.
 function sliceIntervals(N,R,trace,q,focus,lo,hi,{nodeCap=10000,envelope=null}={}){
  R=BigInt(R);lo=BigInt(lo);hi=BigInt(hi);
  const D=BigInt(q.denominator??2),y=(q.numerators??q.price2).map(BigInt),S=2*N,qs=queryRows(N,trace);
  check(Number.isInteger(N)&&N>=1&&R>=0n&&D>0n&&y.length===N&&Number.isInteger(focus)&&focus>=0&&focus<N&&lo<=hi,"interval input");
  const stats={nodes:0,diff_solves:0,relaxations:0,propagation_checks:0,anchor_relaxations:0,anchors:0,leaves:0,pruned:0,skips:0},pieces=[];
  let exhausted=false;
  function covered(l,u){
   const intervals=pieces.map(p=>[p.lo,p.hi]).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0);
   let k=l;for(const [a,b] of intervals){if(b<k)continue;if(a>k)return false;if(b>=u)return true;k=b+1n}return false
  }
  function visit(j,es,chosen){
   if(exhausted)return;
   if(stats.nodes>=nodeCap){exhausted=true;return}
   stats.nodes++;
   const upper=solveDiff(N,R,es,stats);
   if(upper[j]===null||D*upper[j]-signed(j,y)<=0n){stats.pruned++;return}
   const a=anchoredMinimum(N,R,es,upper,j,stats);stats.anchors++;
   const M=D*a[j]-signed(j,y);
   let l=lo,u=hi,p=a[2*focus+1],m=a[2*focus];
   if(p!==null){const b=D*p-M+1n;if(b>l)l=b}
   if(m!==null){const b=M-D*m-1n;if(b<u)u=b}
   if(l>u||covered(l,u)){stats.pruned++;return}
   const t=qs.findIndex(q=>violated(a,q));
   if(t<0){
    pieces.push({lo:l,hi:u,slot:j,witness:a});stats.leaves++;return
   }
   check(!chosen.has(t),"selected constraint violated");
   const row=qs[t],choices=row.good.filter(k=>upper[k]!==null).map(k=>({k,t:upper[k]===null?0n:row.D*upper[k]-signed(k,row.y)}));
   choices.push({k:S,t:0n});choices.sort((x,y)=>x.t>y.t?-1:x.t<y.t?1:x.k-y.k);
   const next=new Set(chosen);next.add(t);
   for(const {k} of choices){visit(j,es.concat(edges(row,k,S)),next);if(exhausted||covered(l,u))break}
  }
  for(let j=0;j<S;j++){
   if((j>>1)===focus)continue;
   if(D*R-signed(j,y)<=0n||envelope&&(envelope[j]===null||D*envelope[j]-signed(j,y)<=0n)){stats.skips++;continue}
   visit(j,[],new Set());
   if(exhausted||covered(lo,hi))break;
  }
  if(exhausted)return {status:"unknown",safe:[],unsafe:[],witnesses:pieces,stats};
  const sorted=pieces.map(p=>[p.lo,p.hi]).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0),unsafe=[];
  for(const [l,u] of sorted){let last=unsafe.at(-1);if(last&&l<=last[1]+1n){if(u>last[1])last[1]=u}else unsafe.push([l,u])}
  let safe=[],k=lo;for(const [l,u] of unsafe){if(k<l)safe.push([k,l-1n]);k=u+1n}if(k<=hi)safe.push([k,hi]);
  return {status:"complete",safe,unsafe,witnesses:pieces,stats};
 }

 return {solve,fullWitnesses,findWitness,dominance,capSweeps,sliceIntervals,serialize,eq,le,join};
};
