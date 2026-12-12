// Exact public envelope replay and adaptive query campaign. Node >=18.
import {envelope380} from './envelope.mjs';
import {noveltyPilot380} from './novelty_pilot.mjs';
const campaign=function campaign(E,P){
 const e=E(),check=(v,m)=>{if(!v)throw Error(m)},result=P(),rows=[],H=e.hypotheses(2,1n);
 let prefixes=0,rescued=0,invalid=0;
 for(const r of result.rows){let a=Array(4).fill(1n),tr=[],rowChecks=0,passes=0;
  for(let q of r.trace){tr.push({price2:q.price2.map(BigInt),label:q.label});let out=e.envelope(2,1n,tr,a);a=out.a;passes+=out.passes;rowChecks+=out.rowChecks;let remaining=e.compareExplicit(2,1n,tr,a,H);check(remaining.length===q.survivors,"prefix survivor count");prefixes++}
  let c=e.certificate(a);check(c.feasible===r.joint_feasible,"feasibility parity");if(c.feasible&&!r.valid)rescued++;if(!c.feasible)invalid++;
  rows.push({budget:r.budget,arm:r.arm,adversary:r.adversary,original_valid:r.valid,extractor_valid:c.feasible,passes,rowChecks,certificate2:c.price2})}
 const aggregate=result.aggregate.map(r=>{let rs=rows.filter(q=>q.arm===r.arm&&q.budget===r.budget);return {budget:r.budget,arm:r.arm,original_valid:r.valid,extractor_valid:rs.filter(q=>q.extractor_valid).length,mean_extractor_row_checks:rs.reduce((s,q)=>s+q.rowChecks,0)/rs.length}});
 const tests=e.tests(),trees=[];
 for(const [N,R] of [[1,2n],[2,1n],[2,2n],[3,1n]]){let r=e.allAnswers(N,R,"midpoint",Number(2n*R));check(r.worst!==null&&r.worst<=Number(2n*R),"midpoint bound");trees.push(r)}
 const maxConflict=a=>{let m=0n;for(let i=0;i<a.length;i+=2)if(a[i]!==null&&a[i+1]!==null&&a[i]+a[i+1]>m)m=a[i]+a[i+1];return m};
 const wide=[];for(const [N,R] of [[1,16n],[4,8n],[8,4n],[16,2n]]){let a=Array(2*N).fill(R),tr=[],passCount=0;
  while(!e.certificate(a).feasible){let y=e.midpoint(a),z=Array(N).fill(1),old=maxConflict(a);tr.push({price2:y,label:z});let q=e.envelope(N,R,tr,a);a=q.a;passCount+=q.passes;check(maxConflict(a)<=old-1n,"strict max-conflict descent");check(a.every((v,j)=>!(j&1)||v===R),"true positive-demand hypothesis retained")}
  check(tr.length===Number(2n*R),"linear midpoint lower bound");wide.push({N,R,queries:tr.length,passes:passCount,certificate2:e.certificate(a).price2})}
 const adaptive=[];for(const [N,R] of [[1,2n],[2,1n],[2,2n]])for(const policy of ["midpoint","minimax"])for(const adversary of ["max_survivors","positive_preference","seeded_legal"])adaptive.push(e.adaptive(N,R,policy,adversary));
 return e.serial({scope:"public finite reference and algebraic envelope audit; no model or independent-root generalization claim",tests,trace_replay:{runs:rows.length,prefixes,rescued,invalid,aggregate,rows},all_admissible_midpoint_trees:trees,linear_midpoint_witness:wide,adaptive});
};
const r=campaign(envelope380,noveltyPilot380);
console.log(JSON.stringify(r,null,2));
