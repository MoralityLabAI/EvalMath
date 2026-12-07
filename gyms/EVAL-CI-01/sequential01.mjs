// EVAL-CI-02: exact sequential contextual observability fixture. Node >=18.
// All weights and costs use quarter-units. No dependencies or network.
// node sequential01.mjs > sequential_receipt.json
function sequential01(){
  const assert=(v,m)=>{if(!v)throw Error(m)};
  const weights=[];
  for(let a=0;a<=4;a++)for(let b=0;b<=4-a;b++)for(let c=0;c<=4-a-b;c++)weights.push([a,b,c,4-a-b-c]);
  const add=(a,b)=>a+b, sum=a=>a.reduce(add,0);
  const choices=["allow","deny","defer"];
  // All loss terms have denominator 16, for mass denominator 4 and cost denominator 4.
  const terminal=(p,q,c,a)=>a==="allow"?4*q:a==="deny"?4*p:c*(p+q);
  const opt=(p,q,c)=>Math.min(4*p,4*q,c*(p+q));
  const plans=choices.map(a=>({stop:a})).concat(choices.flatMap(a=>choices.map(b=>({next:[a,b]}))));
  const outcomes=(p,q,c,k,x,plan)=>{
    const i=2*x,mp=p[i]+p[i+1],mq=q[i]+q[i+1];
    return plan.stop?terminal(mp,mq,c,plan.stop):k*(mp+mq)+terminal(p[i],q[i],c,plan.next[0])+terminal(p[i+1],q[i+1],c,plan.next[1]);
  };
  function calculate(p,q,c,k){
    const details=[];
    for(let x=0;x<2;x++){
      const i=2*x,mp=p[i]+p[i+1],mq=q[i]+q[i+1];
      const stop=opt(mp,mq,c),refined=opt(p[i],q[i],c)+opt(p[i+1],q[i+1],c),buy=k*(mp+mq)+refined;
      assert(refined<=stop,"refinement inequality");
      details.push({x,mp,mq,stop,refined,buy,value:Math.min(stop,buy),optimal:buy<stop?"acquire":buy>stop?"stop":"tie",threshold_cost_quarters:mp+mq?{numerator:stop-refined,denominator:mp+mq}:null});
    }
    const predicted=sum(details.map(d=>d.value));
    const enumerated=Math.min(...plans.flatMap(a=>plans.map(b=>outcomes(p,q,c,k,0,a)+outcomes(p,q,c,k,1,b))));
    assert(predicted===enumerated,"Bellman optimum");
    return {p,q,deferral_cost_quarters:c,acquisition_cost_quarters:k,denominator:16,details,predicted,enumerated};
  }
  let grids=0,policyEvaluations=0,strictAcquire=0,ties=0,zeroMass=0;
  for(const p of weights)for(const q of weights)for(let c=0;c<=4;c++){
    let prev=-1;
    for(let k=0;k<=4;k++){
      const r=calculate(p,q,c,k);
      assert(r.predicted>=prev,"cost monotonicity");prev=r.predicted;
      grids++;policyEvaluations+=plans.length**2;
      for(const d of r.details){strictAcquire+=+(d.optimal==="acquire");ties+=+(d.optimal==="tie");zeroMass+=+(d.mp+d.mq===0);}
      if(k===0)assert(r.predicted===sum(r.details.map(d=>d.refined)),"free evidence equality");
    }
  }
  const witnesses=[
    {name:"one informative context",...calculate([2,0,1,1],[0,2,1,1],4,1)},
    {name:"same context, break-even acquisition",...calculate([2,0,1,1],[0,2,1,1],4,2)},
    {name:"zero-mass context",...calculate([4,0,0,0],[0,4,0,0],4,0)},
    {name:"free terminal deferral",...calculate([2,0,1,1],[0,2,1,1],0,1)}
  ];
  return {schema:"eval-ci-02/v1",evidence_class:"exact finite enumeration",normalized_mass_denominator:4,distributions:weights.length,grid_cases:grids,policy_evaluations:policyEvaluations,strict_acquire_context_cases:strictAcquire,tie_context_cases:ties,zero_mass_context_cases:zeroMass,witnesses,scope:"One optional evidence purchase, two initial observations, two possible evidence outcomes per observation; terminal allow/deny/defer. All risks are summed class-conditional losses. No empirical model data."};
}
console.log(JSON.stringify(sequential01(),null,2));
