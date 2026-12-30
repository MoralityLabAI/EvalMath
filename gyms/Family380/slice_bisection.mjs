// Fixed-dimension range-bit-sensitive extremal-price query algorithm.
// Rational dyadic prices; exact certificate against every transcript-consistent hypothesis.
export const sliceBisection380=function sliceBisection380(){
 const check=(v,m)=>{if(!v)throw Error(m)},floor=(x,d)=>x>=0n?x/d:(x-d+1n)/d;
 const abs=x=>x<0n?-x:x;
 const eq=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
 const pow2ceil=x=>{let p=1n,n=0;while(p<x){p*=2n;n++}return n};
 const gcd=(a,b)=>{a=abs(a);b=abs(b);while(b){[a,b]=[b,a%b]}return a};
 const serial=x=>JSON.parse(JSON.stringify(x,(_,v)=>typeof v==="bigint"?v.toString():v));
 function normalized(num,den){let g=num.reduce((a,b)=>gcd(a,b),den);return {numerators:num.map(v=>v/g),denominator:den/g}}
 function queryBound(N,R){R=BigInt(R);if(N===0||R===0n)return 0n;let L=BigInt(pow2ceil(4n*R+2n));return L*(queryBound(N-1,6n*R)+1n)+queryBound(N-1,R)}
 function solve(N,R,oracle,{queryCap=1000000}={}){
   R=BigInt(R);check(Number.isInteger(N)&&N>=1&&R>=0n,"domain");
   let stats={queries:0,slice_calls:0,bisections:0,max_denominator:1n,max_depth:0};
   let brackets=[];
   function run(n,r,ask,depth){
     stats.slice_calls++;stats.max_depth=Math.max(stats.max_depth,depth);
     if(n===0||r===0n)return Array(n).fill(0n);
     let lo=-2n*r-1n,hi=2n*r+1n,loActual=false,hiActual=false;
     // At last coordinate k/2, t=max(0,last surplus).
     // Shift and double the first n-1 demands: 2(a_s-t) lies in [-6r,2r].
     // The recursive query oracle uses these scaled coordinates.
     function slice(k){
       let prefix=run(n-1,6n*r,(p,D)=>{
         const z=ask(p.concat(k*D),2n*D);return z.slice(0,n-1)
       },depth+1);
       const z=ask(prefix.concat(k),2n);
       return z[n-1]
     }
     while(hi-lo>1n){let k=lo+(hi-lo)/2n,z=slice(k);stats.bisections++;
       if(z===1){lo=k;loActual=true}else{hi=k;hiActual=true}
     }
     // Adjacent doubled-price bounds contain exactly one integer price.
     const x=floor(hi,2n);
     check(2n*x>=lo&&2n*x<=hi&&abs(x)<=r,"bracket integer");
     if(depth===0)brackets.push({lo2:lo,hi2:hi,lo_actual:loActual,hi_actual:hiActual,chosen:x});
     // For every consistent original hypothesis, the last-coordinate demands
     // are now met. A final unscaled projection reduces the rest to n-1.
     const prefix=run(n-1,r,(p,D)=>ask(p.concat(x*D),D).slice(0,n-1),depth+1);
     return prefix.concat(x)
   }
   function ask(p,D){
    check(p.length===N&&D>0n,"rational query shape");
    if(++stats.queries>queryCap)throw Error("query cap exceeded");
    const q=normalized(p,D);if(q.denominator>stats.max_denominator)stats.max_denominator=q.denominator;
    const z=oracle(q);check(z.length===N&&z.every(v=>v===1||v===-1),"oracle label");return z;
   }
   const y=run(N,R,ask,0);
   check(y.every(v=>abs(v)<=R),"price bounds");
   check(BigInt(stats.queries)<=queryBound(N,R),"analytic query bound");
   return {price:y,stats,bound:queryBound(N,R),root_bracket:brackets[0]??null}
 }
 function surplus(h,q){return h.map((a,j)=>a===null?null:q.denominator*a-BigInt(j&1?1:-1)*q.numerators[j>>1])}
 function compatible(h,q,z){let d=surplus(h,q),m=null;for(let v of d)if(v!==null&&(m===null||v>m))m=v;
  return m===null||m<0n||d.every((v,j)=>v===null||v!==m||(j&1?1:-1)*z[j>>1]===1)}
 function valid(h,y){return h.every((a,j)=>a===null||BigInt(j&1?1:-1)*y[j>>1]>=a)}
 function hs(N,R){
  let H=[];function go(a){if(a.length===2*N){if(a.some(v=>v!==null))H.push(a);return}go(a.concat(null));for(let k=-R;k<=R;k++)go(a.concat(k))}go([]);return H
 }
 function labels(N){return Array.from({length:2**N},(_,i)=>Array.from({length:N},(_,j)=>(i>>j)&1?1:-1))}
 function replay(N,R,policy,seed=38008){
  const H=hs(N,R),Z=labels(N);let M=H,trace=[];
  const r=solve(N,R,q=>{
   let opt=Z.map((z,i)=>({z,i,rem:M.filter(h=>compatible(h,q,z))})).filter(p=>p.rem.length);
   check(opt.length,"nonempty reply");
   if(policy==="max_survivors")opt.sort((a,b)=>b.rem.length-a.rem.length||a.i-b.i);
   else if(policy==="positive_preference")opt.sort((a,b)=>b.i-a.i);
   else if(policy==="seeded_legal"){seed=(Math.imul(seed,1664525)+1013904223)>>>0;opt=[opt[(seed>>>8)%opt.length]]}
   else throw Error("oracle policy");
   const p=opt[0];M=p.rem;trace.push({...q,label:p.z,survivors:M.length});return p.z
  });
  check(M.length&&M.every(h=>valid(h,r.price)),"all transcript hypotheses satisfied");
  return {N,R,policy,initial:H.length,survivors:M.length,...r,trace}
 }
 function exhaustive1(R){
  const H=hs(1,R);let leaves=0,nodes=0,worst=0,cache=new Set();
  // Replay deterministic program from its root; branch on each legal next response.
  function visit(zs){
   let M=H,idx=0,choices=null;
   try{let r=solve(1,R,q=>{
     if(idx===zs.length){choices=[-1,1].filter(z=>M.some(h=>compatible(h,q,[z])));throw "BRANCH"}
     const z=zs[idx++];M=M.filter(h=>compatible(h,q,[z]));check(M.length,"illegal replay prefix");return [z]
   });check(idx===zs.length&&M.every(h=>valid(h,r.price)),"exhaustive leaf certificate");leaves++;worst=Math.max(worst,r.stats.queries)}
   catch(err){if(err!=="BRANCH")throw err;nodes++;for(let z of choices)visit(zs.concat(z))}
  }
  visit([]);return {R,internal_nodes:nodes,leaves,worst,analytic_bound:queryBound(1,R)}
 }
 return {solve,queryBound,replay,exhaustive1,compatible,valid,hs,serial,labels,eq}
};
