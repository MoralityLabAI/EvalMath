// Full-slot exact expert market from upstream prices.tex, one expert per hypothesis.
// Node >=18; N<=2 finite arrangement grid. Exponential expert set, not the efficient four-slot algorithm.
const market380 = function market380(){
 const check=(v,m)=>{if(!v)throw Error(m)};
 function suite(N,R){
  const slots=2*N,H=[],radix=2*R+2;
  for(let key=1;key<radix**slots;key++){let t=key,S=[];for(let s=0;s<slots;s++){let a=t%radix;t=Math.floor(t/radix);if(a)S.push({i:s>>1,h:(s&1)?1:-1,a:a-1-R})}H.push(S)}
  const P=[];function grid(p){if(p.length===N){P.push(p);return}for(let i=-2*R;i<=2*R;i++)grid(p.concat(i))}grid([]);
  const Z=Array.from({length:1<<N},(_,z)=>Array.from({length:N},(_,i)=>(z>>i)&1?1:-1));
  let K=1,limit=1n,pow2=1n; // K odd and (3/2)^((K-1)/2)>M suffices
  while(limit<=BigInt(H.length)*pow2){K+=2;limit*=3n;pow2*=2n}
  // coordinates and utilities are doubled; weights multiplied by common factor 2 per round
  const U=P.map(p=>H.map(S=>Math.max(0,...S.map(s=>2*s.a-s.h*p[s.i]))));
  const A=P.map((p,i)=>H.map((S,j)=>S.filter(s=>2*s.a-s.h*p[s.i]===U[i][j])));
  const G=P.map((p,i)=>Z.map(z=>H.map((_,j)=>Math.min(...A[i][j].map(s=>s.h*z[s.i]),...(U[i][j]===0?[0]:[])))));
  const L=P.map((p,i)=>Z.map(z=>H.map((_,j)=>A[i][j].every(s=>s.h*z[s.i]===1))));
  function select(w){let bi=0,bv=null;for(let p=0;p<P.length;p++){let v=0n;for(let h=0;h<H.length;h++)if(U[p][h])v+=w[h]*BigInt(U[p][h]);if(bv===null||v<bv){bi=p;bv=v}}return bi}
  function med(qs){return Array.from({length:N},(_,i)=>qs.map(p=>P[p][i]).sort((a,b)=>a-b)[qs.length>>1])}
  function verify(m,y){return m.every(h=>H[h].every(s=>2*s.a<=s.h*y[s.i]))}
  let wealthChecks=0;
  function step(w,p,z){let before=w.reduce((a,b)=>a+b,0n),after=w.map((x,i)=>x*BigInt(2+G[p][z][i]));check(after.reduce((a,b)=>a+b,0n)<=2n*before,"market nonincrease");wealthChecks++;return after}
  function run(mode,hidden=null,seed=0){let w=H.map(()=>1n),m=H.map((_,i)=>i),qs=[],history=[];
   for(let k=0;k<K;k++){
    const p=select(w),choices=Z.map((z,i)=>({i,left:m.filter(h=>L[p][i][h])})).filter(c=>hidden===null||L[p][c.i][hidden]);
    if(!choices.length)return {kind:"hidden_inconsistent_at_query",queries:k};
    let c;if(mode==="adversarial"){choices.sort((a,b)=>b.left.length-a.left.length||a.i-b.i);c=choices[0]}else if(mode==="random"){seed=(Math.imul(seed,1664525)+1013904223)>>>0;c=choices[(seed>>>8)%choices.length]}else{c=choices[0]}
    const updates=Z.map((_,i)=>step(w,p,i));w=updates[c.i];m=c.left;qs.push(p);history.push({price2:P[p],label:Z[c.i],survivors:m.length});
   }
   const y=med(qs);check(verify(m,y),"median satisfies every surviving hypothesis");if(hidden!==null)check(m.includes(hidden),"true hypothesis retained");
   return {kind:m.length?"nonempty_certified":"empty_certified",survivors:m.length,queries:K,certificate2:y,history}
  }
  const trials=[run("adversarial"),run("first")];
  for(let s=1;s<=8;s++)trials.push(run("random",null,s));
  const samples=N===1?H.map((_,i)=>i):Array.from({length:16},(_,i)=>Math.floor(i*(H.length-1)/15));
  for(const h of samples)trials.push(run("adversarial",h));
  const kinds={};for(const t of trials)kinds[t.kind]=(kinds[t.kind]||0)+1;
  return {N,R,hypotheses:H.length,price_grid:P.length,rounds:K,hidden_hypotheses_attempted:samples.length,trial_counts:kinds,wealth_checks:wealthChecks,example:trials[0],note:"Full signed slots, absent slots, negative/zero/positive integer demands; exact half-integral minimizers for N<=2. Hidden-conditioned runs may halt if no legal answer exists. Empty surviving set is vacuous and reported separately."}
 }
 return [suite(1,1),suite(2,1),suite(2,2)]
};
console.log(JSON.stringify(market380(),null,2));
