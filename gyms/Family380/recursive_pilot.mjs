// Reduced-budget recursive investment experiment, not a theorem replay.
import {solve} from './cell_moments.mjs';
import {marketEngine} from './market_engine.mjs';
const reducedRecursive=function reducedRecursive(e){
 const {check,sum,serial}=e,N=2,R=1n,B=16384n,etaDen=16n;
 const groups=[e.repeated(0,1),e.repeated(0,-1),e.repeated(1,1),e.repeated(1,-1),
  e.plain([[0,1],[1,-1],[0,-1],[1,1]]),
  {...e.plain([[0,-1],[1,1],[0,1],[1,-1]]),pivot:{level:0,i:0,h:1}},
  {...e.plain([[0,1],[1,1],[0,-1],[1,-1]]),pivot:{level:1,i:1,h:-1}}];
 const H=[];for(let k=1;k<256;k++){let t=k,S=[];for(let j=0;j<4;j++){let a=t%4;t=Math.floor(t/4);if(a)S.push({i:j>>1,h:(j&1)?1:-1,a:BigInt(a-2)})}H.push(S)}
 const labels=[[-1,-1],[1,-1],[-1,1],[1,1]];
 function compatible(S,y,z){const v=S.map(s=>2n*s.a-BigInt(s.h)*y[s.i]),m=v.reduce((a,b)=>a>b?a:b);return m<0n||S.every((s,i)=>v[i]!==m||s.h*z[s.i]===1)}
 function median(Y){return Array.from({length:N},(_,i)=>Y.map(y=>y[i]).sort((a,b)=>a<b?-1:a>b?1:0)[Y.length>>1])}
 function assessment(m,y){let violated=0,worst=0n;for(let S of m){let v=S.map(s=>2n*s.a-BigInt(s.h)*y[s.i]).reduce((a,b)=>a>b?a:b);if(v>0n)violated++;if(v>worst)worst=v}
  // Is there a joint certificate at all? Interval intersection per coordinate.
  const lo=Array(N).fill(-2n*R),hi=Array(N).fill(2n*R);
  for(let S of m)for(let s of S){let a=2n*s.a;if(s.h===1&&a>lo[s.i])lo[s.i]=a;if(s.h===-1&&-a<hi[s.i])hi[s.i]=-a}
  const feasible=lo.every((x,i)=>x<=hi[i]);return {survivors:m.length,violated_hypotheses:violated,worst_surplus2:worst,joint_feasible:feasible,certificate_valid:m.length>0&&violated===0,example_certificate2:feasible?lo:null}
 }
 function run(schedule,policy,flat=false){
  let m=H.slice(),trace=[],solverEvaluations=0,marketCertificates=0,wealthChecks=0,maxCells=0;
  function query(y){let opts=labels.map((z,i)=>({z,i,m:m.filter(s=>compatible(s,y,z))}));
   if(policy==="max_survivors")opts.sort((a,b)=>b.m.length-a.m.length||a.i-b.i);
   else if(policy==="positive_preference")opts.sort((a,b)=>Number(b.m.length>0)-Number(a.m.length>0)||b.i-a.i);
   else throw Error("unknown policy");
   const p=opts[0];m=p.m;trace.push({price2:y,label:p.z,survivors:m.length});return p.z;
  }
  function market(cells,hist){let bound=2n*R*BigInt(1+hist.length);
   for(let a=0;a<4;a++){const r=e.minimize(R,groups,cells,N,hist,bound);solverEvaluations+=r.evaluations;if(r.cert.valid){marketCertificates++;return r.y}bound*=2n}
   throw Error("no global certificate in expanding price box");
  }
  function track(cells){maxCells=Math.max(maxCells,cells.reduce((s,g)=>s+g.length,0))}
  function reduce(cells,den){while(den%2n===0n&&cells.every(g=>g.every(c=>c.w%2n===0n))){den/=2n;cells=cells.map(g=>g.map(c=>({...c,w:c.w/2n})))}return {cells,den}}
  function recurse(cells,hist,l){
   if(l===schedule.length){check(hist.length%2===1,"odd leaf depth");return {y:median(hist),cells,den:1n}}
   let den=1n,Y=[];
   for(let p=0;p<schedule[l];p++){
    const before=e.wealth(cells),y=market(cells,hist),child=recurse(cells,hist.concat([y]),l+1);
    const x=child.y,z=query(x),v=x.map((a,i)=>a>y[i]?1:a<y[i]?-1:z[i]);Y.push(x);
    const parent=e.update(R,groups,cells,y,hist,v),probeDen=etaDen*B*child.den;
    const combined=parent.map((g,j)=>{let out=[],d=groups[j].pivot?5:4;
     for(let a of g)for(let b of child.cells[j]){let rows=a.rows.concat(b.rows),m=e.moments(R,d,rows);if(m[0])out.push({rows,m,w:(B-1n)*a.w*child.den+etaDen*b.w})}
     check(sum(out.map(c=>c.m[0]))===sum(cells[j].map(c=>c.m[0])),"recursive partition");return out});
    check(e.wealth(combined)<=before*probeDen,"total wealth nonincrease");wealthChecks++;
    let reduced=reduce(combined,probeDen);cells=reduced.cells;den*=reduced.den;track(cells);
   }
   check(Y.length%2===1,"odd probes");return {y:median(Y),cells,den};
  }
  let cells=e.fresh(R,groups),initial=e.wealth(cells),result;
  if(flat){let Y=[],den=1n;
   for(let k=0;k<schedule[0];k++){
    let y=market(cells,[]),z=query(y),next=e.update(R,groups,cells,y,[],z);Y.push(y);
    check(e.wealth(next)<=16n*e.wealth(cells),"flat wealth");wealthChecks++;
    let reduced=reduce(next,16n);cells=reduced.cells;den*=reduced.den;track(cells);
   }
   result={y:median(Y),cells,den};
  }else result=recurse(cells,[],0);
  check(e.wealth(result.cells)<=initial*result.den,"root wealth");
  return serial({policy,mode:flat?"flat":"recursive",schedule,oracle_queries:trace.length,market_certificates:marketCertificates,wealth_checks:wealthChecks,objective_evaluations:solverEvaluations,max_cells:maxCells,return_price2:result.y,...assessment(m,result.y),trace})
 }
 let rows=[run([3,1,1],"max_survivors"),run([9],"max_survivors",true)];
 check(rows[0].oracle_queries===rows[1].oracle_queries,"matched oracle budget");
 return {scope:"selected groups, reduced odd depth 3 and branching [3,1,1]; all 255 full-slot hypotheses in verifier; not the paper's theorem schedule; one deterministic adversarial policy",experts:Number(e.wealth(e.fresh(R,groups))),rows};
};
console.log(JSON.stringify(reducedRecursive(marketEngine(solve)),null,2));
