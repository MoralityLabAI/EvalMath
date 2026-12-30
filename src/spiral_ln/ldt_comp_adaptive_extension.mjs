/* LDT-COMP follow-on: executed finite calibration and recursive abstraction experiments. */
export function extension(){
  const assert=(p,m)=>{if(!p)throw Error(m||"assertion failed")};
  const gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){[a,b]=[b,a%b]}return a||1n};
  const F=(n,d=1)=>{n=BigInt(n);d=BigInt(d);assert(d!==0n);if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]};
  const add=(a,b)=>F(a[0]*b[1]+b[0]*a[1],a[1]*b[1]), neg=a=>F(-a[0],a[1]), mul=(a,b)=>F(a[0]*b[0],a[1]*b[1]), cmp=(a,b)=>a[0]*b[1]-b[0]*a[1], s=a=>a[1]===1n?String(a[0]):a.join("/"), dec=a=>Number(a[0])/Number(a[1]), Z=F(0);
  const max=(a,b)=>cmp(a,b)>=0n?a:b;
  const K=Array.from({length:101},(_,k)=>BigInt(k));
  function choose(n,t){let c=1n;for(let i=1;i<=t;i++)c=c*BigInt(n-i+1)/BigInt(i);return c}
  const weight=(k,n,t)=>k**BigInt(t)*(100n-k)**BigInt(n-t);
  const gain=k=>5n*k-100n;
  const checkCounts={};let moments=0;
  const fixed=[];
  // Closed-form least squares on off-support examples: prediction qhat=t/n.
  for(const n of [1,2,4,8,16,32]){
    let risk=Z,worst=Z;
    for(const k of K){
      let mass=0n,err=0n,r=0n;const den=100n**BigInt(n);
      for(let t=0;t<=n;t++){const w=choose(n,t)*weight(k,n,t);mass+=w;
        err+=w*(100n*BigInt(t)-BigInt(n)*k)**2n;
        const C=5*t>n;const d=gain(k);r+=w*(C?(d<0n?-d:0n):(d>0n?d:0n))}
      assert(mass===den);assert(cmp(F(err,den*10000n*BigInt(n)**2n),F(k*(100n-k),10000n*BigInt(n)))===0n);moments++;
      const regret=F(r,100n*den);risk=add(risk,mul(F(1,101),regret));worst=max(worst,regret)
    }
    fixed.push({samples:n,average_regret:s(risk),average_decimal:dec(risk),worst_regret:s(worst),worst_decimal:dec(worst)})
  }
  checkCounts["04_distillation_moment_cases"]=moments;
  // Exact adaptive sampling, prior uniform over q=k/100. qhat is not required for Bayes policy.
  function posterior(n,t){let m=0n,d=0n,p=0n;for(const k of K){const w=weight(k,n,t);m+=w;d+=w*gain(k);p+=w*k}assert(m>0n);return {stop:max(Z,F(d,100n*m)),p:F(p,100n*m)}}
  const horizon=16;
  const sampleCost=F(1,200);
  const cache=new Map();
  function optimal(n,t){const key=n+":"+t;if(cache.has(key))return cache.get(key);const {stop,p}=posterior(n,t);
    let best={v:stop,N:Z,action:"stop"};
    if(n<horizon){const one=optimal(n+1,t+1),none=optimal(n+1,t),q=add(F(1),neg(p));const v=add(neg(sampleCost),add(mul(p,one.v),mul(q,none.v)));
      if(cmp(v,stop)>0n)best={v,N:add(F(1),add(mul(p,one.N),mul(q,none.N))),action:"sample"}}
    cache.set(key,best);return best
  }
  const policy=optimal(0,0);
  function fixedBayes(n){let gross=Z;for(let t=0;t<=n;t++){let m=0n;for(const k of K)m+=weight(k,n,t);const p=F(choose(n,t)*m,101n*100n**BigInt(n));gross=add(gross,mul(p,posterior(n,t).stop))}return add(gross,neg(mul(sampleCost,F(n))))}
  let bestFixed={n:0,v:fixedBayes(0)};for(let n=1;n<=horizon;n++){const v=fixedBayes(n);if(cmp(v,bestFixed.v)>0n)bestFixed={n,v};assert(cmp(policy.v,v)>=0n)}
  checkCounts["10_adaptive_sampling_posterior_states"]=cache.size;
  const perfect=F(K.reduce((a,k)=>a+(gain(k)>0n?gain(k):0n),0n),10100);
  // 10: abstraction menu is a lattice of experiment-induced partitions.
  // Each probe reveals selected bits of an 8-state latent mechanism. Costs independent of state.
  const g=Array.from({length:8},(_,x)=>x===7?56:-8), masks=[1,2,4,3,5,6,7],costs=[F(1),F(1),F(1),F(8,5),F(8,5),F(8,5),F(3)];
  const bitcount=x=>{let n=0;while(x){n+=x&1;x>>=1}return n};
  function groups(S,m){const M=new Map();for(const x of S){const o=x&m;if(!M.has(o))M.set(o,[]);M.get(o).push(x)}return [...M.values()]}
  function stop(S){return max(Z,F(S.reduce((a,x)=>a+g[x],0),S.length))}
  function search(S,known){let best=[stop(S),null];for(let j=0;j<masks.length;j++){const m=masks[j];if((m&known)===m)continue;let v=neg(costs[j]);for(const child of groups(S,m))v=add(v,mul(F(child.length,S.length),search(child,known|m)[0]));if(cmp(v,best[0])>0n)best=[v,m]}return best}
  const states=[0,1,2,3,4,5,6,7],root=search(states,0);assert(s(root[0])==="21/4"&&root[1]===1);
  let fixedBest=Z;for(let chosen=0;chosen<128;chosen++){let m=0,c=Z;for(let j=0;j<7;j++)if(chosen>>j&1){m|=masks[j];c=add(c,costs[j])}
    let v=neg(c);for(const child of groups(states,m))v=add(v,mul(F(child.length,8),stop(child)));fixedBest=max(v,fixedBest)}
  assert(s(fixedBest)==="22/5");
  checkCounts["10_fixed_abstraction_subsets"]=128;
  // 09: weighted local repairs can choose different counterlogical outcomes.
  // Hard x = y; query forces x=0. z free. Soft y=1 (incompatible) and z alternatives.
  let count=0, examples=[];
  for(let wy=1;wy<=8;wy++)for(let wz=1;wz<=8;wz++)for(let wn=1;wn<=8;wn++){
    const costs=[wy+wz,wy+wn],m=Math.min(...costs),support=[0,4].filter((_,i)=>costs[i]===m);
    let exhaustive=[];for(let a=0;a<8;a++){const x=a&1,y=a>>1&1,z=a>>2&1;if(x!==y||x!==0)continue;const c=wy*(1-y)+wz*(1-z)+wn*z;if(c===m)exhaustive.push(a);else assert(c>m)}
    assert(exhaustive.join()===support.join());count++;
    if(wy===1&&wz===2&&[1,2,3].includes(wn))examples.push({wy,wz,wn,min_cost:m,support})
  }
  checkCounts["09_weighted_repair_cases"]=count;
  return {evidence:"exact rational finite synthetic fitting and dynamic programming; no neural checkpoints",checkCounts,fixed_distillation:fixed,
    adaptive_calibration:{horizon,cost:s(sampleCost),no_sample:s(fixedBayes(0)),perfect_information:s(perfect),best_fixed_n:bestFixed.n,best_fixed:s(bestFixed.v),best_fixed_decimal:dec(bestFixed.v),adaptive:s(policy.v),adaptive_decimal:dec(policy.v),expected_samples:s(policy.N),expected_samples_decimal:dec(policy.N),root_action:policy.action,advantage_decimal:dec(add(policy.v,neg(bestFixed.v)))},
    abstraction_lattice:{adaptive:s(root[0]),first_mask:root[1],fixed:s(fixedBest),all_individual_fixed:"4",direct_oracle:"4"},weighted_repairs:examples};
}
