// Greatest transcript-consistent demand envelope: public-only exact finite verifier.
// Node >=18; integer/half-integer queries, BigInt demands, explicit verification limited to small domains.
export const envelope380=function envelope380(){
 const ck=(v,m)=>{if(!v)throw Error(m)},max=(a,b)=>a===null?b:b===null?a:a>b?a:b;
 const floor2=x=>x>=0n?x/2n:(x-1n)/2n;
 const signed=(j,y)=>((j&1)?1n:-1n)*BigInt(y[j>>1]);
 const lab=(j,z)=>((j&1)?1:-1)*z[j>>1];
 const enc=a=>a===null?"absent":a.toString();
 function validate(N,R,trace){ck(Number.isInteger(N)&&N>0&&R>=0n,"domain");for(const {price2:y,label:z} of trace){ck(y.length===N&&z.length===N&&z.every(x=>x===1||x===-1),"query shape");for(const x of y)BigInt(x)}}
 function compatible(a,y,z){
  let largest=null;for(let j=0;j<a.length;j++)if(a[j]!==null)largest=max(largest,2n*a[j]-signed(j,y));
  return largest===null||largest<0n||a.every((b,j)=>b===null||2n*b-signed(j,y)!==largest||lab(j,z)===1);
 }
 function envelope(N,R,trace,start=null,{maxPasses=100000}={}){
  R=BigInt(R);validate(N,R,trace);const S=2*N;
  // For incremental use, start must be the verified greatest envelope for a
  // prefix of this transcript. A caller cannot supply an arbitrary lower cap.
  let a=start?start.slice():Array(S).fill(R),passes=0,decreases=0,rowChecks=0;
  ck(a.length===S&&a.every(b=>b===null||typeof b==="bigint"&&b>=-R&&b<=R),"initial cap");
  while(true){
   if(++passes>maxPasses)throw Error("descent cap exceeded");
   let b=a.slice();
   for(const {price2:y,label:z} of trace){
    let t=0n;
    for(let j=0;j<S;j++)if(a[j]!==null&&lab(j,z)===1)t=max(t,2n*a[j]-signed(j,y));
    for(let j=0;j<S;j++)if(a[j]!==null&&lab(j,z)===-1){
      rowChecks++;const bound=floor2(t+signed(j,y)-1n);
      if(bound<-R)b[j]=null;else if(b[j]!==null&&bound<b[j])b[j]=bound;
    }
   }
   let change=0;for(let j=0;j<S;j++)if(b[j]!==a[j])change++;
   if(!change){ck(trace.every(q=>compatible(a,q.price2,q.label)),"fixed point consistent");return {a,passes,decreases,rowChecks}}
   decreases+=change;a=b;
  }
 }
 function certificate(a){
  if(a.every(x=>x===null))return {nonempty:false,feasible:false,price2:null,conflict:0n};
  let y=[],conflict=0n;
  for(let i=0;i<a.length;i+=2){let m=a[i],p=a[i+1];
    if(m!==null&&p!==null&&m+p>0n)conflict+=m+p;
    let x=0n;if(p!==null&&2n*p>x)x=2n*p;if(m!==null&&-2n*m<x)x=-2n*m;y.push(x);
  }
  return {nonempty:true,feasible:conflict===0n,price2:conflict===0n?y:null,conflict};
 }
 function midpoint(a){
  let y=[];for(let i=0;i<a.length;i+=2){let m=a[i],p=a[i+1];y.push(m===null?(p===null?0n:2n*p):p===null?-2n*m:p-m)}return y
 }
 function rank(a,R){return a.reduce((s,b)=>s+(b===null?0n:b+R+1n),0n)}
 function hypotheses(N,R){
  R=Number(R);ck(N<=3&&R<=3,"explicit reference cap");let H=[];function go(a){if(a.length===2*N){if(a.some(x=>x!==null))H.push(a);return}go(a.concat(null));for(let k=-R;k<=R;k++)go(a.concat(BigInt(k)))}go([]);return H
 }
 function explicitEnvelope(H,trace,N){
  let remain=H.filter(a=>trace.every(q=>compatible(a,q.price2,q.label))),a=Array(2*N).fill(null);
  for(let h of remain)for(let j=0;j<a.length;j++)a[j]=max(a[j],h[j]);
  return {a,remain}
 }
 const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
 const labels=N=>Array.from({length:2**N},(_,i)=>Array.from({length:N},(_,j)=>(i>>j)&1?1:-1));
 function grid(N,R){let Y=[];function go(a){if(a.length===N){Y.push(a);return}for(let v=-2n*R;v<=2n*R;v++)go(a.concat(v))}go([]);return Y}
 function chooseMinimax(N,R,trace,a){
  let best=null,solveCalls=0,rowChecks=0,passes=0,ls=labels(N);
  function greater(x,y){return x[0]>y[0]||x[0]===y[0]&&x[1]>y[1]}
  for(let y of grid(N,R)){
   let worst=[-1n,-1n];
   for(let z of ls){let q=envelope(N,R,trace.concat([{price2:y,label:z}]),a);solveCalls++;rowChecks+=q.rowChecks;passes+=q.passes;
    const c=certificate(q.a);if(!c.nonempty)continue;
    let v=[c.conflict,rank(q.a,R)];if(greater(v,worst))worst=v;
   }
   if(worst[0]<0n)throw Error("no nonempty response to query");
   if(best===null||greater(best.worst,worst))best={y,worst}
  }
  return {...best,solveCalls,rowChecks,passes}
 }
 function compareExplicit(N,R,trace,a,H){
  const x=explicitEnvelope(H,trace,N);ck(equal(a,x.a),"envelope enumeration mismatch");ck(x.remain.length===0||x.remain.every(h=>h.every((b,j)=>b===null||a[j]!==null&&a[j]>=b)),"upper envelope");
  let c=certificate(a);if(c.feasible)ck(x.remain.every(h=>h.every((b,j)=>b===null||2n*b<=signed(j,c.price2))),"extracted certificate");
  return x.remain
 }
 function tests(){
  let exhaustive=0,random=0,prefix=0,nonempty=0,certificateChecks=0,seed=38005;
  function verify(N,R,H,trace){let a=envelope(N,R,trace).a,prev=envelope(N,R,trace.slice(0,-1)).a,b=envelope(N,R,trace,prev).a;ck(equal(a,b),"incremental parity");let rem=compareExplicit(N,R,trace,a,H);prefix++;if(rem.length)nonempty++;if(certificate(a).feasible)certificateChecks++}
  for(let R of [1n,2n]){let N=1,H=hypotheses(N,R),Q=grid(N,R).flatMap(y=>labels(N).map(z=>({price2:y,label:z})));
   for(let q of Q)for(let r of Q){verify(N,R,H,[q,r]);exhaustive++}
  }
  const rng=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
  for(const [N,R] of [[2,1n],[2,2n],[3,1n]]){let H=hypotheses(N,R),Y=grid(N,R),Z=labels(N);for(let k=0;k<32;k++){let trace=[];for(let t=0;t<4;t++){trace.push({price2:Y[rng(Y.length)],label:Z[rng(Z.length)]});verify(N,R,H,trace);random++}}}
  const lower=[];
  for(const R of [1n,4n,16n,128n,1024n]){let trace=[{price2:[0n],label:[1]},{price2:[0n],label:[-1]}],q=envelope(1,R,trace);
   ck(equal(q.a,[-1n,-1n])&&q.passes===Number(R+2n),"linear descent example");lower.push({R:R.toString(),passes:q.passes,rowChecks:q.rowChecks})
  }
  return {exhaustive_two_query_traces:exhaustive,random_prefix_checks:random,all_checks:prefix,nonempty,certificateChecks,linear_descent:lower};
 }
 function adaptive(N,R,policy,adversary,cap=15,seed=38005){
  let H=hypotheses(N,R),M=H,a=Array(2*N).fill(R),trace=[],stats={envelope_solves:0,passes:0,rowChecks:0,verification_prefixes:0};
  while(trace.length<cap&&!certificate(a).feasible){
   let y;
   if(policy==="midpoint")y=midpoint(a);
   else if(policy==="minimax"){let r=chooseMinimax(N,R,trace,a);y=r.y;stats.envelope_solves+=r.solveCalls;stats.passes+=r.passes;stats.rowChecks+=r.rowChecks}
   else throw Error("policy");
   let possible=labels(N).map((z,i)=>({z,i,left:M.filter(h=>compatible(h,y,z))})).filter(p=>p.left.length);
   ck(possible.length,"legal reply");
   if(adversary==="max_survivors")possible.sort((a,b)=>b.left.length-a.left.length||a.i-b.i);
   else if(adversary==="positive_preference")possible.sort((a,b)=>b.i-a.i);
   else if(adversary==="seeded_legal"){seed=(Math.imul(seed,1664525)+1013904223)>>>0;possible=[possible[(seed>>>8)%possible.length]]}
   else throw Error("adversary");
   let {z,left}=possible[0];trace.push({price2:y,label:z});M=left;
   let q=envelope(N,R,trace,a);stats.envelope_solves++;stats.passes+=q.passes;stats.rowChecks+=q.rowChecks;
   if(policy==="midpoint")ck(rank(q.a,R)<rank(a,R),"midpoint progress");
   a=q.a;let remain=compareExplicit(N,R,trace,a,H);ck(remain.length===M.length,"oracle parity");stats.verification_prefixes++;
  }
  return {N,R,policy,adversary,queries:trace.length,survivors:M.length,envelope:a,...certificate(a),stats,trace}
 }
 function allAnswers(N,R,policy,cap){
  // Exhaust possible nonempty answer transcripts of the deterministic policy.
  // Dedup observations for cache keys; no selection on verifier truth.
  let memo=new Map(),terminals=0,failures=0,states=0;
  const key=tr=>[...new Set(tr.map(q=>q.price2.map(String).join(",")+"|"+q.label.join(",")))].sort().join(";");
  function dfs(trace,a,left){
   if(certificate(a).feasible){terminals++;return 0}
   if(left===0){failures++;return Infinity}
   let k=key(trace)+"#"+left;if(memo.has(k))return memo.get(k);states++;
   let y=policy==="midpoint"?midpoint(a):chooseMinimax(N,R,trace,a).y,worst=0;
   for(let z of labels(N)){let tr=trace.concat([{price2:y,label:z}]),q=envelope(N,R,tr,a);if(q.a.every(b=>b===null))continue;
    if(policy==="midpoint")ck(rank(q.a,R)<rank(a,R),"strict midpoint rank");worst=Math.max(worst,1+dfs(tr,q.a,left-1))
   }
   memo.set(k,worst);return worst
  }
  const worst=dfs([],Array(2*N).fill(R),cap);
  return {N,R,policy,cap,worst:Number.isFinite(worst)?worst:null,states,terminals,failures};
 }
 const serial=x=>JSON.parse(JSON.stringify(x,(_,v)=>typeof v==="bigint"?v.toString():v));
 return {envelope,certificate,midpoint,rank,explicitEnvelope,hypotheses,compareExplicit,tests,adaptive,allAnswers,serial,enc};
};
