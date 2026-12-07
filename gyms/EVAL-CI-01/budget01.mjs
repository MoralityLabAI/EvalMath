// EVAL-CI-03: finite adaptive verification with pathwise budgets. Node >=18.
// Run: node budget01.mjs > budget_receipt.json. No dependencies, network or agent calls.
// Exact integer loss units: quarter loss times class-mass counts; denominator 32 per request,
// denominator 256 for two independent requests. Equal-prior expected loss, not summed risks.
// All policies and evidence are abstract; no live authorization or deployment data.
function budget01(){
  const assert=(v,m)=>{if(!v)throw Error(m)};
  const sum=xs=>xs.reduce((a,b)=>a+b,0);
  const pop=n=>((n&1)+((n>>1)&1)+((n>>2)&1));
  const decisions=["allow","deny","defer"], sources=[0,1,2];
  const terminal=(p,q,c,d)=>d==="allow"?4*q:d==="deny"?4*p:c*(p+q);
  // Joint distributions over all three sources preserve correlations.
  // Budget units are distinct from loss (fee) units, both chosen as integers.
  const mass=(r,mask,bits)=>{
    let p=0,q=0;
    for(let i=0;i<8;i++)if((i&mask)===bits){p+=r.p[i];q+=r.q[i];}
    return [p,q];
  };
  function optimal(r,c,fees,units,B,continuation=null){
    const nextMass=continuation?.mass??1;
    const future=continuation?.values??Array(B+1).fill(0);
    const memo=new Map();
    function solve(mask,bits,b){
      const key=[mask,bits,b].join("/");
      if(memo.has(key))return memo.get(key);
      const [p,q]=mass(r,mask,bits),m=p+q;
      const candidates=decisions.map(d=>({kind:"stop",decision:d,cost:nextMass*terminal(p,q,c,d)+m*future[b]}));
      for(const s of sources)if(!(mask&(1<<s))&&units[s]<=b){
        const bit=1<<s,child0=solve(mask|bit,bits,b-units[s]),child1=solve(mask|bit,bits|bit,b-units[s]);
        candidates.push({kind:"query",source:s,cost:fees[s]*m*nextMass+child0.cost+child1.cost});
      }
      const best=candidates.reduce((x,y)=>y.cost<x.cost?y:x);
      const value={...best,mask,bits,b,p,q};memo.set(key,value);return value;
    }
    const root=solve(0,0,B);
    return {value:root.cost,root,states:memo.size,policy:[...memo.values()]};
  }
  // Independent enumeration: build all feasible deterministic tree loss values,
  // traversing explicit possible worlds rather than memoized bitmask states.
  function exhaustive(r,c,fees,units,B,continuation=null){
    const nextMass=continuation?.mass??1,future=continuation?.values??Array(B+1).fill(0);
    const worlds=r.p.map((p,i)=>({i,p,q:r.q[i]}));
    function enumerate(ws,available,b){
      const p=sum(ws.map(w=>w.p)),q=sum(ws.map(w=>w.q)),m=p+q;
      const values=decisions.map(d=>terminal(p,q,c,d)*nextMass+m*future[b]);
      for(const s of available)if(units[s]<=b){
        const rest=available.filter(j=>j!==s);
        const low=enumerate(ws.filter(w=>!(w.i&(1<<s))),rest,b-units[s]);
        const high=enumerate(ws.filter(w=>w.i&(1<<s)),rest,b-units[s]);
        for(const l of low)for(const h of high)values.push(fees[s]*m*nextMass+l+h);
      }
      return values;
    }
    const vals=enumerate(worlds,sources,B);
    return {value:vals.reduce((a,b)=>Math.min(a,b),Infinity),policies:vals.length};
  }
  function fixed(r,c,fees,units,B){
    let best=Infinity,bestMask=null;
    for(let mask=0;mask<8;mask++){
      const chosen=sources.filter(s=>mask&(1<<s));
      if(sum(chosen.map(s=>units[s]))>B)continue;
      let v=sum(chosen.map(s=>fees[s]))*sum([...r.p,...r.q]);
      for(let bits=0;bits<8;bits++)if((bits&mask)===bits){
        const [p,q]=mass(r,mask,bits);v+=Math.min(...decisions.map(d=>terminal(p,q,c,d)));
      }
      if(v<best){best=v;bestMask=mask;}
    }
    return {value:best,mask:bestMask};
  }
  function greedy(r,c,fees,units,B){
    function go(mask,bits,b){
      const [p,q]=mass(r,mask,bits),m=p+q;
      const stop=Math.min(...decisions.map(d=>terminal(p,q,c,d)));
      let best=stop,chosen=null;
      for(const s of sources)if(!(mask&(1<<s))&&units[s]<=b){
        const bit=1<<s;
        const leaf=(n)=>{const [x,y]=mass(r,mask|bit,n);return Math.min(...decisions.map(d=>terminal(x,y,c,d)))};
        const v=fees[s]*m+leaf(bits)+leaf(bits|bit);
        if(v<best){best=v;chosen=s;}
      }
      if(chosen===null)return stop;
      const bit=1<<chosen;
      return fees[chosen]*m+go(mask|bit,bits,b-units[chosen])+go(mask|bit,bits|bit,b-units[chosen]);
    }
    return go(0,0,B);
  }
  const a=(xs)=>({p:xs[0],q:xs[1]});
  const mux={p:Array.from({length:8},(_,i)=>((i&1)?(i>>2)&1:(i>>1)&1)?0:1),q:Array.from({length:8},(_,i)=>((i&1)?(i>>2)&1:(i>>1)&1)?1:0)};
  const xor={p:Array.from({length:8},(_,i)=>((i&1)^((i>>1)&1))?0:1),q:Array.from({length:8},(_,i)=>((i&1)^((i>>1)&1))?1:0)};
  const first=a([[0,2,2,0,0,0,0,0],[0,0,0,4,0,0,0,0]]);
  const second=a([[3,1,0,0,0,0,0,0],[4,0,0,0,0,0,0,0]]);
  const same=a([[1,0,1,0,1,0,1,0],[1,0,1,0,1,0,1,0]]);
  const fully=a([[4,0,0,0,0,0,0,0],[0,4,0,0,0,0,0,0]]);
  const redundant=a([[4,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,4]]);
  let seed=0x83d147a5;
  function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed>>>16;}
  const randomWeights=()=>{const v=Array(8).fill(0);for(let i=0;i<4;i++)v[rand()%8]++;return v;};
  const fixtures=[mux,xor,first,second,same,fully,redundant,...Array.from({length:25},()=>({p:randomWeights(),q:randomWeights()}))];
  assert(fixtures.every(r=>sum(r.p)===4&&sum(r.q)===4),"mass normalization");
  let grid=0,policies=0,adaptiveWins=0,greedyFailures=0;
  const byBudget={};
  for(const r of fixtures)for(const c of [0,1,2,4])for(const fees of [[0,0,0],[1,1,1],[0,1,2]])for(const units of [[1,1,1],[1,1,2]]){
    let prev=Infinity;
    for(let b=0;b<=3;b++){
      const dp=optimal(r,c,fees,units,b),ex=exhaustive(r,c,fees,units,b),fx=fixed(r,c,fees,units,b),g=greedy(r,c,fees,units,b);
      assert(dp.value===ex.value,"adaptive exhaustive equality");
      assert(dp.value<=fx.value&&dp.value<=g,"baseline lower bound");
      assert(dp.value<=prev,"budget monotonicity");prev=dp.value;
      grid++;policies+=ex.policies;adaptiveWins+=+(dp.value<fx.value);greedyFailures+=+(dp.value<g);
      const t=byBudget[b]??={cases:0,policies:0,adaptive_wins:0,greedy_failures:0};
      t.cases++;t.policies+=ex.policies;t.adaptive_wins+=+(dp.value<fx.value);t.greedy_failures+=+(dp.value<g);
    }
  }
  // Additional higher-budget unequal-fee fixture at the full tree frontier.
  const full=optimal(mux,4,[1,0,2],[1,1,2],4),fullEx=exhaustive(mux,4,[1,0,2],[1,1,2],4);
  assert(full.value===fullEx.value,"higher-budget check");
  function batch(r1,r2,c,fees,units,B){
    const m1=sum([...r1.p,...r1.q]),m2=sum([...r2.p,...r2.q]);
    const continuations=Array.from({length:B+1},(_,b)=>optimal(r2,c,fees,units,b).value);
    const independent=Array.from({length:B+1},(_,b)=>exhaustive(r2,c,fees,units,b));
    assert(independent.every((x,b)=>x.value===continuations[b]),"second request enumeration");
    const dp=optimal(r1,c,fees,units,B,{mass:m2,values:continuations});
    const ex=exhaustive(r1,c,fees,units,B,{mass:m2,values:independent.map(x=>x.value)});
    assert(dp.value===ex.value,"batch exhaustive equality");
    let fixedAllocation=Infinity,split=null;
    for(let b=0;b<=B;b++){
      const loss=optimal(r1,c,fees,units,b).value*m2+m1*continuations[B-b];
      if(loss<fixedAllocation){fixedAllocation=loss;split=[b,B-b];}
    }
    assert(dp.value<=fixedAllocation,"shared online cap dominates reservation");
    return {value:dp.value,fixedAllocation,split,denominator:4*m1*m2,first_policy:dp.policy,second_values:continuations,
      enumerated_first_policies:ex.policies,enumerated_second_policies:sum(independent.map(x=>x.policies))};
  }
  let batchCases=0,batchWins=0,batchPolicies=0;
  for(const r1 of fixtures.slice(0,7))for(const r2 of fixtures.slice(0,7))for(const c of [1,4])for(const fees of [[0,0,0],[1,0,2]]){
    let prev=Infinity;
    for(let b=0;b<=3;b++){
      const v=batch(r1,r2,c,fees,[1,1,2],b);
      assert(v.value<=prev,"batch budget monotonicity");prev=v.value;
      batchCases++;batchWins+=+(v.value<v.fixedAllocation);
      batchPolicies+=v.enumerated_first_policies+v.enumerated_second_policies;
    }
  }
  const witness=(name,r,c,fees,units,b)=>{
    const dp=optimal(r,c,fees,units,b),fx=fixed(r,c,fees,units,b),g=greedy(r,c,fees,units,b);
    return {name,joint:r,deferral_cost_quarters:c,query_fees_quarters:fees,query_units:units,budget:b,denominator:4*sum([...r.p,...r.q]),optimal:dp.value,fixed_subset:fx.value,greedy:g,policy:dp.policy};
  };
  const witnesses=[witness("XOR synergy",xor,4,[0,0,0],[1,1,1],2),witness("adaptive selector",mux,4,[0,0,0],[1,1,1],2),witness("identical classes",same,4,[0,0,0],[1,1,1],3),witness("free terminal deferral",mux,0,[1,1,1],[1,1,1],3)];
  assert(witnesses[0].optimal===0&&witnesses[0].greedy===16,"XOR witness");
  assert(witnesses[1].optimal===0&&witnesses[1].fixed_subset===8,"adaptive witness");
  const bw=batch(first,second,4,[0,0,0],[1,1,2],2);
  assert(bw.value===120&&bw.fixedAllocation===128,"online shared budget witness");
  return {schema:"eval-ci-03/v1",evidence_class:"exact finite enumeration",single_grid_cases:grid,single_policy_evaluations:policies,byBudget,adaptive_wins_over_fixed_subset:adaptiveWins,greedy_failures:greedyFailures,additional_budget4_policy_evaluations:fullEx.policies,batch_cases:batchCases,batch_adaptive_wins:batchWins,batch_policy_evaluations:batchPolicies,witnesses,batch_witness:{first,second,...bw},limitations:["Rational joint finite laws are stipulated and known, no calibration of live evidence sources.","One request permits up to three binary evidence sources, each used at most once; query cost, fee and hard pathwise budget are distinct.","Two-request batch model assumes independent requests with known laws, additive loss and a common realized pathwise query budget. Cross-request correlation and expected-budget randomization are not modeled.","Batch exhaustive verifier enumerates all first-request trees with independently enumerated optimal continuations, not the Cartesian product of all full-batch trees.","Generated fixtures are not independent empirical observations; no deployment or statistical inference."]};
}
console.log(JSON.stringify(budget01(),null,2));
