// Certified root-slice reuse and simultaneous freezing of resolved coordinates.
export const reuse380=function reuse380(G,S){
 const check=(v,m)=>{if(!v)throw Error(m)},abs=x=>x<0n?-x:x,floor=(x,d)=>x>=0n?x/d:(x-d+1n)/d;
 const gcd=(a,b)=>{a=abs(a);b=abs(b);while(b)[a,b]=[b,a%b];return a};
 const normalize=(p,D)=>{let g=p.reduce((a,b)=>gcd(a,b),D);return {numerators:p.map(x=>x/g),denominator:D/g}};
 const qkey=q=>q.denominator+"|"+q.numerators.join(",");
 function solve(N,R,oracle,{reuse=true,blocks=true,order="max_conflict",queryCap=1000000,nodeCap=5000,initialTrace=[],sweeps=4,intervalCache=false}={}){
  R=BigInt(R);check(Number.isInteger(N)&&N>0&&R>=0n,"domain");check([false,true,'lazy'].includes(intervalCache),"interval cache mode");
  let trace=[],unique=new Map(),a=Array(2*N).fill(R),fixed=Array(N).fill(null),lastSlice=new Map(),focusOrder=[],cache=new Map(),proofs=[],cacheUses=[],promotion=new Map();
  let stats={queries:0,unique_observations:0,distinct_prices:0,envelope_calls:0,envelope_caps:0,envelope_nodes:0,envelope_capped_nodes:0,envelope_graph_calls:0,envelope_sweep_exact:0,cap_passes:0,cap_row_checks:0,dominance_calls:0,dominance_unknown:0,dominance_nodes:0,interval_calls:0,interval_nodes:0,interval_unknown:0,interval_anchor_relaxations:0,interval_cache_hits:0,interval_cap_hits:0,interval_direct_hits:0,interval_proofs:0,interval_promotions:0,interval_promotion_budget:0,graph_relaxations:0,graph_propagation_checks:0,graph_node_upper_budget:0,reused_slices:0,slice_fallbacks:0,slice_subqueries:0,block_fixed:0,bracket_fixed:0,root_bisections:0};
  function ask(p,D){check(++stats.queries<=queryCap,"query cap");let q=normalize(p,D),z=oracle(q);check(z.length===N&&z.every(x=>x===1||x===-1),"label");
   let obs={...q,label:z.slice()};trace.push(obs);unique.set(qkey(q)+"|"+z.join(","),obs);return z
  }
  const history=()=>[...unique.values()];
  function addwork(s,kind){stats[kind]+=s.nodes;stats.graph_relaxations+=s.relaxations;stats.graph_propagation_checks+=s.propagation_checks}
  function refresh(){
   stats.envelope_calls++;
   if(sweeps>0){
    let q=G.capSweeps(N,R,history(),a,{passes:sweeps});check(G.le(q.a,a),"cap grew");a=q.a;
    stats.cap_passes+=q.stats.passes;stats.cap_row_checks+=q.stats.row_checks;
    if(q.exact){stats.envelope_sweep_exact++;return}
   }
   stats.envelope_graph_calls++;stats.graph_node_upper_budget+=nodeCap;
   try{let r=G.solve(N,R,history(),{nodeCap});check(G.le(r.a,a),"envelope grew");a=r.a;addwork(r.stats,"envelope_nodes")}
   catch(err){if(!String(err).includes("branch cap exceeded"))throw err;stats.envelope_caps++;check(err.stats,"missing capped work receipt");addwork(err.stats,"envelope_nodes");stats.envelope_capped_nodes+=err.stats.nodes}
  }
  function coordConflict(i){let m=a[2*i],p=a[2*i+1];return m===null||p===null?0n:m+p}
  function coordCert(i){let m=a[2*i],p=a[2*i+1];if(m!==null&&p!==null&&m+p>0n)return null;
   let x=0n;if(p!==null&&p>x)x=p;if(m!==null&&-m<x)x=-m;return x
  }
  function freezeBlocks(){if(!blocks)return;for(let i=0;i<N;i++)if(fixed[i]===null){let x=coordCert(i);if(x!==null){fixed[i]=x;stats.block_fixed++}}}
  function midpoint2(i){let m=a[2*i],p=a[2*i+1];return m===null?(p===null?0n:2n*p):p===null?-2n*m:p-m}
  function active(){return fixed.map((x,i)=>x===null?i:-1).filter(i=>i>=0)}
  function select(I){
   if(order==="reverse")return I.at(-1);
   if(order==="forward")return I[0];
   check(order==="max_conflict"||order==="min_conflict","order");
   return I.reduce((b,i)=>{let x=coordConflict(i),y=coordConflict(b);return order==="max_conflict"?x>y?i:b:x<y?i:b})
  }
  function lift(rest,focus,k,p,D){let q=fixed.map(x=>x===null?0n:2n*D*x);for(let j=0;j<rest.length;j++)q[rest[j]]=p[j];q[focus]=k*D;return q}
  function certify(q,focus){
   // All cache proposals are expressed on the doubled integer grid.
   check(q.denominator===2n,"doubled grid");
   const k=q.numerators[focus],key=focus+"|"+q.numerators.filter((_,i)=>i!==focus).join(",");
   const contains=(intervals,x)=>intervals.some(([l,u])=>l<=x&&x<=u);
   function store(safe,kind,receipt){
    if(!safe.length)return null;
    const id=proofs.length,record={id,kind,focus,query:{numerators:q.numerators.slice(),denominator:2n},prefix:trace.length,safe:safe.map(x=>x.slice()),receipt};
    proofs.push(record);if(!cache.has(key))cache.set(key,[]);cache.get(key).push(record);stats.interval_proofs++;
    return record
   }
   if(intervalCache){
    for(let record of cache.get(key)??[])if(contains(record.safe,k)){
     stats.interval_cache_hits++;if(record.kind==="upper_cap")stats.interval_cap_hits++;
     cacheUses.push({proof:record.id,prefix:trace.length,k});return true
    }
   }
   // Cheap independent certificate from a sound upper bound. When
   // nuisance surpluses are nonpositive, ALL focus prices are safe.
   let good=true;for(let i=0;i<N;i++)if(i!==focus)for(let h of [-1,1]){let v=a[2*i+(h===1?1:0)];if(v!==null&&q.denominator*v>BigInt(h)*q.numerators[i])good=false}
   if(good){if(intervalCache)store([[-2n*R,2n*R]],"upper_cap",{upper:a.slice()});return true}
   // Lazy promotion amortizes interval construction: first collect two
   // successful point certificates at distinct focus prices, then spend
   // at most their cumulative graph-node cost on ONE full interval attempt.
   let promote=promotion.get(key);
   const lazyReady=intervalCache==="lazy"&&promote&&promote.points.size>=2&&!promote.attempted&&promote.nodes>0;
   if(intervalCache===true||lazyReady){
    let budget=nodeCap;
    if(lazyReady){promote.attempted=true;budget=Math.min(nodeCap,promote.nodes);stats.interval_promotions++;stats.interval_promotion_budget+=budget}
    stats.interval_calls++;stats.graph_node_upper_budget+=budget;
    let r=G.sliceIntervals(N,R,history(),q,focus,-2n*R,2n*R,{nodeCap:budget,envelope:a});addwork(r.stats,"interval_nodes");stats.interval_anchor_relaxations+=r.stats.anchor_relaxations;
    if(r.status==="complete"){
     store(r.safe,"interval_search",{upper:a.slice(),unsafe:r.unsafe,witnesses:r.witnesses,stats:r.stats});
     if(contains(r.safe,k)){stats.interval_direct_hits++;return true}
     return false
    }
    stats.interval_unknown++;
   }
   stats.dominance_calls++;stats.graph_node_upper_budget+=nodeCap;
   let r=G.dominance(N,R,history(),q,[focus],{nodeCap,envelope:a});addwork(r.stats,"dominance_nodes");
   if(r.status==="unknown")stats.dominance_unknown++;
   if(intervalCache&&r.status==="certified"){
    store([[k,k]],"point_search",{upper:a.slice(),stats:r.stats});
    if(intervalCache==="lazy"){if(!promote){promote={points:new Set(),nodes:0,attempted:false};promotion.set(key,promote)}promote.points.add(String(k));promote.nodes+=r.stats.nodes}
   }
   return r.status==="certified";
  }
  for(const q of initialTrace){check(q.numerators.length===N&&q.label.length===N&&q.label.every(v=>v===1||v===-1)&&BigInt(q.denominator)>0n,"initial history");let obs={...normalize(q.numerators.map(BigInt),BigInt(q.denominator)),label:q.label.slice()};trace.push(obs);unique.set(qkey(obs)+"|"+obs.label.join(","),obs)}
  if(initialTrace.length)refresh();
  freezeBlocks();
  while(active().length){
   let focus=select(active());focusOrder.push(focus);
   // For fair ablation keep the same virtual bracket as unmodified slice.
   let lo=-2n*R-1n,hi=2n*R+1n;
   while(hi-lo>1n&&fixed[focus]===null){
    let k=lo+(hi-lo)/2n,rest=active().filter(i=>i!==focus),chosen=null;
    if(reuse){
     const candidates=[];
     if(lastSlice.has(focus))candidates.push(rest.map(i=>lastSlice.get(focus)[i]));
     candidates.push(rest.map(midpoint2),rest.map(()=>0n));
     const seen=new Set();
     for(let p of candidates){const key=p.join(",");if(seen.has(key))continue;seen.add(key);let q={numerators:lift(rest,focus,k,p,1n),denominator:2n};
      if(certify(q,focus)){chosen=p;stats.reused_slices++;break}
     }
    }
    if(chosen===null){
     stats.slice_fallbacks++;
     if(rest.length){
      let before=stats.queries;
      let r=S.solve(rest.length,6n*R,q=>{let z=ask(lift(rest,focus,k,q.numerators,q.denominator),2n*q.denominator);return rest.map(i=>z[i])},{queryCap:queryCap-stats.queries});
      chosen=r.price;stats.slice_subqueries+=stats.queries-before;
     }else chosen=[];
    }
    const p=lift(rest,focus,k,chosen,1n),z=ask(p,2n)[focus];lastSlice.set(focus,p.slice());stats.root_bisections++;
    if(z===1)lo=k;else hi=k;
    refresh();freezeBlocks();
   }
   if(fixed[focus]===null){let x=floor(hi,2n);check(2n*x>=lo&&2n*x<=hi&&abs(x)<=R,"bracket");fixed[focus]=x;stats.bracket_fixed++}
  }
  stats.initial_observations=initialTrace.length;stats.unique_observations=unique.size;stats.distinct_prices=new Set(trace.map(qkey)).size;
  // The inductive slice proof, exact dominance tests and verified upper
  // envelope freezes guarantee this output even if a graph cap was hit.
  return {price:fixed,stats,focusOrder,trace,proofs,cacheUses,settings:{reuse,blocks,order,nodeCap,sweeps,intervalCache}}
 }
 function replay(N,R,adversary,arm,seed=38009){
  let H=S.hs(N,R),M=H,Z=S.labels(N);
  const ask=q=>{let opts=Z.map((z,i)=>({z,i,rem:M.filter(h=>S.compatible(h,q,z))})).filter(o=>o.rem.length);check(opts.length,"no reply");
    if(adversary==="max_survivors")opts.sort((a,b)=>b.rem.length-a.rem.length||a.i-b.i);
    else if(adversary==="positive_preference")opts.sort((a,b)=>b.i-a.i);
    else if(adversary==="seeded_legal"){seed=(Math.imul(seed,1664525)+1013904223)>>>0;opts=[opts[(seed>>>8)%opts.length]]}
    else throw Error("adversary");
    M=opts[0].rem;return opts[0].z
  };
  const prior=arm.initialTrace??[];
  for(const q of prior){M=M.filter(h=>S.compatible(h,q,q.label));check(M.length,"inconsistent initial history")}
  const r=arm.name==="slice"?S.solve(N,R,ask):solve(N,R,ask,arm);
  check(M.length>0&&M.every(h=>S.valid(h,r.price)),"invalid certificate "+arm.name);
  return {N,R,adversary,arm:arm.name,survivors:M.length,valid:true,price:r.price,stats:r.stats,focusOrder:r.focusOrder??[],...(arm.returnTrace?{trace:r.trace,proofs:r.proofs,cacheUses:r.cacheUses}:{})}
 }
 return {solve,replay}
};
