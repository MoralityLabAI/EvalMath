// Select midpoint or slice bisection by their proven oracle-call bounds.
import {envelope380} from './envelope.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
const hybrid380=function hybrid380(E,S){
 const check=(v,m)=>{if(!v)throw Error(m)};
 function solve(N,R,ask,{queryCap=1000000}={}){
  R=BigInt(R);
  if(!Number.isInteger(N)||N<1||R<0n)throw Error("domain");
  const sb=S.queryBound(N,R),mb=2n*R;
  if(sb<mb)return {method:"slice",...S.solve(N,R,ask,{queryCap})};
  let trace=[],a=Array(2*N).fill(R),passes=0,rowChecks=0;
  while(true){
   let c=E.certificate(a);
   if(c.feasible||!c.nonempty){
    // The envelope certificate is expressed in doubled prices. Because
    // demands are integral, its coordinates are even.
    const price=c.nonempty?c.price2.map(x=>{check(x%2n===0n,"integer output");return x/2n}):Array(N).fill(0n);
    check(BigInt(trace.length)<=mb,"midpoint query bound");
    return {method:"midpoint",price,bound:mb,stats:{queries:trace.length,passes,rowChecks},nonempty:c.nonempty}
   }
   if(trace.length>=queryCap)throw Error("query cap");
   let y=E.midpoint(a),z=ask({numerators:y,denominator:2n});
   check(z.length===N&&z.every(v=>v===1||v===-1),"label");
   trace.push({price2:y,label:z});
   let next=E.envelope(N,R,trace,a,{maxPasses:Math.min(10000000,Number(2n*BigInt(N)*(2n*R+1n)+1n))});
   passes+=next.passes;rowChecks+=next.rowChecks;a=next.a;
  }
 }
 function tests(){
  let rows=[];
  for(let [N,R] of [[1,1n],[1,16n],[2,1n],[2,2n],[3,1n]])for(let mode of ["max_survivors","positive_preference"]){
   let H=S.hs(N,R),M=H,labels=S.labels(N);
   let q=solve(N,R,p=>{
     let opts=labels.map((z,i)=>({z,i,M:M.filter(h=>S.compatible(h,p,z))})).filter(q=>q.M.length);
     if(mode==="max_survivors")opts.sort((a,b)=>b.M.length-a.M.length||a.i-b.i);else opts.sort((a,b)=>b.i-a.i);
     M=opts[0].M;return opts[0].z;
   });
   check(M.every(h=>S.valid(h,q.price)),"hybrid certificate");rows.push({N,R,mode,...q,survivors:M.length});
  }
  let crossover=[];
  for(let N of [1,2,3,4,5]){let R=1n;while(S.queryBound(N,R)>=2n*R)R*=2n;crossover.push({N,first_tested_power_of_two_favoring_slice:R,midpoint_bound:2n*R,slice_bound:S.queryBound(N,R)})}
  return S.serial({rows,crossover,scope:"query-bound dispatcher, not wall-clock optimizer; exact tests at small dimensions"});
 }
 return {solve,tests}
};
const h=hybrid380(envelope380(),sliceBisection380());
export const solve=h.solve;
import {pathToFileURL} from 'node:url';
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(h.tests(),null,2));
