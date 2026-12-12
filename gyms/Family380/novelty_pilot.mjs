// Family380: public development-only exact explicit reference for novelty and budget allocation.
// Node >=18; --summary omits per-query traces.
const noveltyPilot380 = function noveltyPilot380({budgets=[9,15],policies=["max_survivors","positive_preference","seeded_legal"],seed=38005}={}){
 const check=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0n);
 const N=2,R=1,B=16384n,E=16n,slots=[{i:0,h:-1},{i:0,h:1},{i:1,h:-1},{i:1,h:1}];
 const repeated=s=>({s:Array(4).fill(s)}),groups=[...slots.map((_,i)=>repeated(i)),{s:[1,2,0,3]},{s:[0,3,1,2],p:{level:0,s:1}},{s:[1,3,0,2],p:{level:1,s:2}}];
 const experts=[];
 for(let g of groups){let d=g.p?5:4;function visit(a){if(a.length===d){experts.push({g,a});return}for(let v=-R;v<=R;v++)visit(a.concat(v))}visit([])}
 const H=[];for(let k=1;k<256;k++){let t=k,S=[];for(let j=0;j<4;j++){let a=t%4;t=Math.floor(t/4);if(a)S.push({...slots[j],a:a-2})}H.push(S)}
 const labels=[[-1,-1],[1,-1],[-1,1],[1,1]],directions=[];
 for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++)directions.push([a,b]);
 const profileCache=new Map();
 function profile(y,hist){
  let k=hist.map(q=>q.join(",")).join(";")+"|"+y.join(",");if(profileCache.has(k))return profileCache.get(k);
  let values=new Int16Array(experts.length),masks=new Uint8Array(experts.length);
  for(let j=0;j<experts.length;j++){
   let {g,a}=experts[j];let m=0,mask=16;
   if(!g.p||g.p.level<hist.length){let tau=g.p?2*a[4]-slots[g.p.s].h*hist[g.p.level][slots[g.p.s].i]:0;
    for(let t=0;t<4;t++){let s=slots[g.s[t]],v=2*a[t]-tau-s.h*y[s.i];if(v>m){m=v;mask=1<<g.s[t]}else if(v===m)mask|=1<<g.s[t]}}
   values[j]=m;masks[j]=mask;
  }
  const p={values,masks};if(profileCache.size>=4096)profileCache.clear();profileCache.set(k,p);return p
 }
 function gain(mask,z){let g=mask&16?0:1;for(let s=0;s<4;s++)if(mask&(1<<s))g=Math.min(g,slots[s].h*z[slots[s].i]);return g}
 function compatible(S,y,z){let q=S.map(s=>2*s.a-s.h*y[s.i]),m=Math.max(...q);return m<0||S.every((s,i)=>q[i]!==m||s.h*z[s.i]===1)}
 function assess(M,y){let bad=0,worst=0,lo=[-2,-2],hi=[2,2];for(let S of M){let v=Math.max(...S.map(s=>2*s.a-s.h*y[s.i]));bad+=Number(v>0);worst=Math.max(worst,v);for(let s of S)if(s.h===1)lo[s.i]=Math.max(lo[s.i],2*s.a);else hi[s.i]=Math.min(hi[s.i],-2*s.a)}
  return {survivors:M.length,violated:bad,worst_surplus2:worst,joint_feasible:lo.every((v,i)=>v<=hi[i]),valid:M.length>0&&bad===0}}
 function med(Y){check(Y.length%2===1,"odd median");return [0,1].map(i=>Y.map(y=>y[i]).sort((a,b)=>a-b)[Y.length>>1])}
 const fresh=()=>experts.map(()=>1n);
 function run(arm,adversary,budget){
  let M=H.slice(),trace=[],queries=[],shadow=fresh(),rng=seed,stopped=false,switchAt=null,repeat=0,prev=null;
  const stats={objectives:0,directions:0,expert_utility_terms:0,expert_gain_terms:0,recombination_terms:0,market_solves:0,market_wealth_checks:0,shadow_offmarket_increases:0,forced_novel_queries:0};
  function update(w,y,h,z){let p=profile(y,h);stats.expert_gain_terms+=w.length;return w.map((v,i)=>v*(16n+BigInt(gain(p.masks[i],z))))}
  function market(w,h){
   let bound=2*(1+h.length);
   for(let attempt=0;attempt<4;attempt++){
    let memo=new Map();
    function best(pre){let key=pre.join(",");if(memo.has(key))return memo.get(key);let out;
     if(pre.length===N){stats.objectives++;stats.expert_utility_terms+=w.length;let p=profile(pre,h),v=0n;for(let i=0;i<w.length;i++)if(p.values[i])v+=w[i]*BigInt(p.values[i]);out={y:pre,v}}
     else{let l=-bound,r=bound;while(l<r){let m=l+Math.floor((r-l)/2);if(best(pre.concat(m)).v<=best(pre.concat(m+1)).v)r=m;else l=m+1}out=best(pre.concat(l))}
     memo.set(key,out);return out}
    let q=best([]),p=profile(q.y,h),valid=true;
    for(let v of directions){stats.directions++;stats.expert_gain_terms+=w.length;let g=0n;for(let i=0;i<w.length;i++){let a=gain(p.masks[i],v);if(a)g+=w[i]*BigInt(a)}if(g>0n)valid=false}
    if(valid){stats.market_solves++;return q.y}bound*=2;
   }throw Error("global market certificate failed")
  }
  function oracle(y,source){
   check(trace.length<budget,"query cap");
   let opts=labels.map((z,i)=>({z,i,left:M.filter(S=>compatible(S,y,z))})).filter(o=>o.left.length);
   check(opts.length>0,"no nonempty response");
   if(adversary==="max_survivors")opts.sort((a,b)=>b.left.length-a.left.length||a.i-b.i);
   else if(adversary==="positive_preference")opts.sort((a,b)=>b.i-a.i);
   else if(adversary==="seeded_legal"){rng=(Math.imul(rng,1664525)+1013904223)>>>0;let q=opts[(rng>>>8)%opts.length];opts=[q]}
   else throw Error("adversary");
   let {z,left}=opts[0];M=left;queries.push(y.slice());trace.push({price2:y.slice(),label:z.slice(),survivors:M.length,source});
   if(arm.kind==="fallback"){
     let next=update(shadow,y,[],z);if(sum(next)>16n*sum(shadow))stats.shadow_offmarket_increases++;shadow=next;
   }
   const obs=y.join(",")+"|"+z.join(",");repeat=obs===prev?repeat+1:1;prev=obs;
   if(arm.kind==="fallback"&&!stopped&&repeat>=arm.trigger&&trace.length<budget){switchAt=trace.length;stopped=true;throw "NOVELTY_SWITCH"}
   return z
  }
  function reduce(w,den){while(den%2n===0n&&w.every(v=>v%2n===0n)){w=w.map(v=>v/2n);den/=2n}return {w,den}}
  function recurse(w,h,l){
   if(l===arm.schedule.length)return {y:med(h),w,den:1n};
   let den=1n,Y=[];
   for(let k=0;k<arm.schedule[l];k++){
    let before=sum(w),y=market(w,h),c=recurse(w,h.concat([y]),l+1),x=c.y,z=oracle(x,"recursive"),v=x.map((a,i)=>a>y[i]?1:a<y[i]?-1:z[i]);
    Y.push(x);let p=update(w,y,h,v),d=E*B*c.den;
    stats.recombination_terms+=w.length;
    let combined=p.map((a,i)=>(B-1n)*a*c.den+E*c.w[i]);check(sum(combined)<=before*d,"recombined wealth");stats.market_wealth_checks++;
    let rr=reduce(combined,d);w=rr.w;den*=rr.den;
   }return {y:med(Y),w,den}
  }
  function flat(w,novel){
   while(trace.length<budget){
    let opt=market(w,[]),y=opt;
    if(novel&&queries.some(q=>q.every((v,i)=>v===opt[i]))){
     let candidates=[];for(let a=-2;a<=2;a++)for(let b=-2;b<=2;b++)if(!queries.some(q=>q[0]===a&&q[1]===b))candidates.push([a,b]);
     candidates.sort((a,b)=>Math.abs(a[0]-opt[0])+Math.abs(a[1]-opt[1])-Math.abs(b[0]-opt[0])-Math.abs(b[1]-opt[1])||a[0]-b[0]||a[1]-b[1]);
     if(candidates.length){y=candidates[0];stats.forced_novel_queries++}
    }
    let z=oracle(y,novel?"novel_flat":"flat");let next;
    if(arm.kind==="fallback"){next=shadow} else next=update(w,y,[],z);
    if(y.every((v,i)=>v===opt[i])){check(sum(next)<=16n*sum(w),"optimal flat wealth");stats.market_wealth_checks++}
    w=next;
   }return med(queries)
  }
  let y;
  if(arm.kind==="flat"||arm.kind==="novel")y=flat(fresh(),arm.kind==="novel");
  else{
   try{let w=fresh(),ret=recurse(w,[],0);check(sum(ret.w)<=sum(w)*ret.den,"root wealth");y=ret.y}
   catch(err){if(err!=="NOVELTY_SWITCH")throw err;y=flat(shadow,false)}
  }
  check(trace.length===budget,"matched cap");
  return {arm:arm.id,adversary,budget,schedule:arm.schedule||null,switch_at:switchAt,queries:trace.length,distinct_prices:new Set(queries.map(y=>y.join(","))).size,distinct_observations:new Set(trace.map(t=>t.price2.join(",")+"|"+t.label.join(","))).size,returned_price2:y,...assess(M,y),pooled_median:assess(M,med(queries)),stats,trace};
 }
 const rows=[];
 for(let budget of budgets){
  const schedules=budget===9?[["root",[3,1,1]],["bottom",[1,1,7]]]:budget===15?[["root",[5,1,1]],["middle",[1,7,1]],["bottom",[1,1,13]]]:[];
  check(schedules.length,"unsupported budget");
  const arms=[{id:"flat",kind:"flat"},{id:"novel_flat",kind:"novel"},...schedules.map(([id,schedule])=>({id:"recursive_"+id,kind:"recursive",schedule})),{id:"fallback_root_repeat2",kind:"fallback",trigger:2,schedule:schedules[0][1]},{id:"fallback_root_repeat3",kind:"fallback",trigger:3,schedule:schedules[0][1]}];
  for(let policy of policies)for(let arm of arms)rows.push(run(arm,policy,budget));
 }
 const aggregate=[];
 for(let budget of budgets)for(let arm of [...new Set(rows.filter(r=>r.budget===budget).map(r=>r.arm))]){
  const rs=rows.filter(r=>r.budget===budget&&r.arm===arm);
  aggregate.push({budget,arm,adversaries:rs.length,valid:rs.filter(r=>r.valid).length,joint_feasible:rs.filter(r=>r.joint_feasible).length,mean_survivors:rs.reduce((s,r)=>s+r.survivors,0)/rs.length,mean_distinct_prices:rs.reduce((s,r)=>s+r.distinct_prices,0)/rs.length,mean_objectives:rs.reduce((s,r)=>s+r.stats.objectives,0)/rs.length,mean_expert_terms:rs.reduce((s,r)=>s+r.stats.expert_utility_terms+r.stats.expert_gain_terms+r.stats.recombination_terms,0)/rs.length,switches:rs.filter(r=>r.switch_at!==null).length});
 }
 return {scope:"exact explicit 891-expert development reference; selected structural groups, 255 hypotheses in environment, one seed, matched actual oracle cap; no neural or independent statistical claim",experts:experts.length,seed,aggregate,rows};
};
export {noveltyPilot380};
import {pathToFileURL} from 'node:url';
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
const args=process.argv.slice(2); const result=noveltyPilot380({budgets:args.includes('--nine-only')?[9]:[9,15]});
console.log(JSON.stringify(args.includes('--summary')?{scope:result.scope,experts:result.experts,seed:result.seed,aggregate:result.aggregate}:result,null,2));
}
