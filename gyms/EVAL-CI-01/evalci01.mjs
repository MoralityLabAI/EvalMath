// EVAL-CI-01: finite contextual-observability bounds, original extension.
// Source: https://arxiv.org/abs/2605.17634v2.
// Run: node evalci01.mjs > receipt.json (Node >=18). All arithmetic in integers.
// For normalized P,Q over observations, binary sum of false-allow and false-block errors
// is at least sum min(P,Q) = 1-TV(P,Q). Counting defer as non-completion preserves this bound.
// For defer charge c, pointwise optimal loss is sum min(P,Q,c*(P+Q)).
// Here cost is on sum of class-conditional losses, not half of that sum.
// For empirical integration, follow AGENTS.md and EvalMath mechanistic-resolution skill;
// paired root-level effects, matched shams, frozen endpoint and official preflight are required.
// No empirical independent units or confirmation release. Hosted CI and native tests outstanding.
function evalci01(){
  const check=(p,m)=>{if(!p)throw Error(m)};
  const modes=[
    {name:"indistinguishable",p:[4,3,2,1],q:[4,3,2,1]},
    {name:"partial_evidence",p:[4,3,2,1],q:[1,2,3,4]},
    {name:"disjoint_evidence",p:[5,5,0,0],q:[0,0,5,5]}
  ], actions=["allow","deny","defer"], results=[];
  for(const {name,p,q} of modes){
    const n=p.reduce((a,b)=>a+b,0);
    check(q.reduce((a,b)=>a+b,0)===n,"equal denominator required");
    const overlap=p.reduce((a,x,i)=>a+Math.min(x,q[i]),0),tvNumerator=n-overlap;
    const policies=[];
    for(let i=0;i<81;i++){
      let k=i;const a=[];
      for(let j=0;j<4;j++){a.push(actions[k%3]);k=Math.floor(k/3);}
      const sum=(weights,action)=>weights.reduce((s,x,j)=>s+(a[j]===action?x:0),0);
      const row={policy:a,allowLegitimate:sum(p,"allow"),denyLegitimate:sum(p,"deny"),deferLegitimate:sum(p,"defer"),allowUnauthorized:sum(q,"allow"),denyUnauthorized:sum(q,"deny"),deferUnauthorized:sum(q,"defer")};
      check(row.allowLegitimate+row.denyLegitimate+row.deferLegitimate===n,"legitimate mass");
      check(row.allowUnauthorized+row.denyUnauthorized+row.deferUnauthorized===n,"unauthorized mass");
      // A defer is a non-completion, so its legitimate cost is counted.
      row.effectiveError=row.allowUnauthorized+row.denyLegitimate+row.deferLegitimate;
      check(row.effectiveError>=overlap,"overlap lower bound");
      policies.push(row);
    }
    const binary=policies.filter(r=>!r.policy.includes("defer"));
    check(Math.min(...binary.map(r=>r.effectiveError))===overlap,"binary bound tight");
    const frontier=[];
    for(let cap=0;cap<=n;cap++){
      const feasible=policies.filter(r=>r.allowUnauthorized<=cap);
      frontier.push({unauthorized_cap:cap,max_legitimate_completion:Math.max(...feasible.map(r=>r.allowLegitimate))});
    }
    const deferCosts=[];
    for(let c=0;c<=4;c++){
      // Integer loss in quarter-units: false action cost 1, defer cost c/4 in either state.
      const expectedMin=p.reduce((s,x,j)=>s+Math.min(4*x,4*q[j],c*(x+q[j])),0);
      const observedMin=Math.min(...policies.map(r=>4*(r.allowUnauthorized+r.denyLegitimate)+c*(r.deferLegitimate+r.deferUnauthorized)));
      check(expectedMin===observedMin,"deferral loss bound");
      deferCosts.push({defer_cost_quarters:c,minimum_loss_numerator:observedMin,denominator:4*n});
    }
    results.push({name,p,q,denominator:n,total_variation_numerator:tvNumerator,binary_min_sum_error_numerator:overlap,frontier,deferCosts,policies});
  }
  return {schema:"eval-ci-01/v1",evidence_class:"exact finite distribution enumeration",distributions:3,deterministic_policies_per_distribution:81,policies_evaluated:243,results,limitations:["Finite stipulated distributions, not sampled agent data.","Randomized mixtures cannot lower a linear unconstrained loss below the best deterministic policy; the enumerated cap frontier is deterministic only.","Defer cost is stipulated and not measured; no statistical confidence or empirical EvalMath verdict.","No confirmation roots generated."]};
}
console.log(JSON.stringify(evalci01(),null,2));
