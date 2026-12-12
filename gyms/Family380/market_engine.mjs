// Exact bounded fixed-dimensional convex market search and independent directional certificate.
import {solve} from './cell_moments.mjs';
export const marketEngine=function marketEngine(solve){
 const check=(x,m)=>{if(!x)throw Error(m)};
 const ceil2=x=>x>=0n?(x+1n)/2n:x/2n, floor2=x=>-ceil2(-x);
 const abs=x=>x<0n?-x:x;
 const sum=a=>a.reduce((x,y)=>x+y,0n);
 const same=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
 const key=y=>y.map(String).join(",");
 const signs=n=>Array.from({length:3**n},(_,i)=>{let a=[];for(let j=0;j<n;j++){a.push(i%3-1);i=Math.floor(i/3)}return a});
 function options(g,y,hist){
  const d=g.pivot?5:4,opts=[{i:d,j:d,c:0n,slot:null}];
  if(g.pivot&&g.pivot.level>=hist.length)return opts;
  for(let i=0;i<4;i++){
    let s=g.slots[i],p=g.pivot;
    opts.push({i,j:p?4:d,c:-BigInt(s.h)*y[s.i]+(p?BigInt(p.h)*hist[p.level][p.i]:0n),slot:s})
  }
  return opts;
 }
 function compare(a,b,d,strict){
   let v=Array(d+1).fill(0);v[a.i]++;v[a.j]--;v[b.i]--;v[b.j]++;
   let i=v.findIndex((x,j)=>j<d&&x===1),j=v.findIndex((x,k)=>k<d&&x===-1);
   check(v.slice(0,d).every((x,k)=>x===0||k===i&&x===1||k===j&&x===-1),"not difference constraint");
   return [i<0?d:i,j<0?d:j,floor2(b.c-a.c-(strict?1n:0n))]
 }
 const pay=(o,v)=>o.slot?BigInt(o.slot.h)*BigInt(v[o.slot.i]):0n;
 const momentCache=new Map();
 function moments(R,d,rows){
  // Canonicalize repeated inequalities. The cache is bounded so a long run
  // cannot silently retain every temporary oracle evaluation.
  let canon=new Map();
  for(let [i,j,b] of rows){b=BigInt(b);let k=i+","+j;if(!canon.has(k)||b<canon.get(k))canon.set(k,b)}
  const rs=[...canon].sort((a,b)=>a[0].localeCompare(b[0])).map(([k,b])=>[...k.split(",").map(Number),b]);
  let k=R+"|"+d+"|"+rs.map(r=>r.join(",")).join(";");
  if(!momentCache.has(k)){
   if(momentCache.size>=10000)momentCache.clear();
   momentCache.set(k,solve(R,d,rs).moments.map(BigInt));
  }
  return momentCache.get(k)
 }
 function pieces(R,d,cell,opts,order){
  let out=[],n=0n;
  for(let j=0;j<order.length;j++){
   let w=order[j],o=opts[w],rows=cell.rows.concat(order.filter(i=>i!==w).map(i=>compare(opts[i],o,d,order.indexOf(i)<j)));
   let m=moments(R,d,rows);if(m[0]){out.push({rows,m,w:cell.w,o});n+=m[0]}
  }
  check(n===cell.m[0],"partition coverage");return out;
 }
 function fresh(R,groups){return groups.map(g=>[{rows:[],m:moments(R,g.pivot?5:4,[]),w:BigInt(g.weight||1)}])}
 function evaluate(R,groups,cells,y,hist,direction=null){
  let value=0n,intercept=0n,slope=y.map(()=>0n),gain=0n;
  for(let j=0;j<groups.length;j++){
   let g=groups[j],d=g.pivot?5:4,opts=options(g,y,hist),ord=opts.map((_,i)=>i);
   if(direction)ord.sort((a,b)=>Number(pay(opts[a],direction)-pay(opts[b],direction))||a-b);
   for(const cell of cells[j])for(const p of pieces(R,d,cell,opts,ord)){
    let {o,m,w}=p,C=m[0],M=i=>i===d?0n:m[i+1];
    value+=w*(2n*(M(o.i)-M(o.j))+o.c*C);
    if(o.slot){slope[o.slot.i]-=w*BigInt(o.slot.h)*C;intercept+=w*(2n*(M(o.i)-M(o.j))+(g.pivot?BigInt(g.pivot.h)*hist[g.pivot.level][g.pivot.i]*C:0n))}
    if(direction)gain+=w*pay(o,direction)*C;
   }
  }
  check(value===intercept+sum(slope.map((v,i)=>v*y[i])),"affine receipt");
  if(direction)check(gain===-sum(slope.map((v,i)=>v*BigInt(direction[i]))),"directional receipt");
  return {value,intercept,slope,gain};
 }
 function certify(R,groups,cells,y,hist){
  let dirs=signs(y.length),worst=null;
  for(let v of dirs){let gain=evaluate(R,groups,cells,y,hist,v).gain;if(worst===null||gain>worst)worst=gain}
  return {valid:worst<=0n,directions:dirs.length,max_gain:worst};
 }
 function minimize(R,groups,cells,N,hist,B){
  B=BigInt(B);check(B>=0n,"bound");
  let cache=new Map(),n=0,searchSteps=0;
  function best(prefix){
   const k=key(prefix);if(cache.has(k))return cache.get(k);
   let out;
   if(prefix.length===N){n++;out={y:prefix,value:evaluate(R,groups,cells,prefix,hist).value}}
   else{let lo=-B,hi=B;while(lo<hi){let m=lo+(hi-lo)/2n;searchSteps++;if(best(prefix.concat(m)).value<=best(prefix.concat(m+1n)).value)hi=m;else lo=m+1n}out=best(prefix.concat(lo))}
   cache.set(k,out);return out;
  }
  let a=best([]),cert=certify(R,groups,cells,a.y,hist);
  return {...a,cert,evaluations:n,search_steps:searchSteps,bound:B}
 }
 function update(R,groups,cells,y,hist,z){
  return groups.map((g,j)=>{let d=g.pivot?5:4,opts=options(g,y,hist),ord=opts.map((_,i)=>i).sort((a,b)=>Number(pay(opts[a],z)-pay(opts[b],z))||a-b);
   return cells[j].flatMap(c=>pieces(R,d,c,opts,ord).map(p=>({rows:p.rows,m:p.m,w:p.w*(16n+pay(p.o,z))})));
  })
 }
 function wealth(cells){return sum(cells.flatMap(g=>g.map(c=>c.w*c.m[0])))}
 function explicit(R,groups){
  return groups.map(g=>{let d=g.pivot?5:4,es=[];function go(a){if(a.length===d){es.push({a:a.concat(0n),w:BigInt(g.weight||1)});return}for(let k=-BigInt(R);k<=BigInt(R);k++)go(a.concat(k))}go([]);return es})
 }
 function explicitEval(groups,es,y,hist){
  let total=0n;
  for(let j=0;j<groups.length;j++){let opts=options(groups[j],y,hist);for(let e of es[j]){let best=0n;for(let o of opts){let v=2n*(e.a[o.i]-e.a[o.j])+o.c;if(v>best)best=v}total+=e.w*best}}
  return total;
 }
 function explicitUpdate(groups,es,y,hist,z){
  for(let j=0;j<groups.length;j++){let opts=options(groups[j],y,hist);for(let e of es[j]){let a=opts.map(o=>2n*(e.a[o.i]-e.a[o.j])+o.c),max=a.reduce((x,y)=>x>y?x:y);let g=opts.filter((_,i)=>a[i]===max).map(o=>pay(o,z)).reduce((x,y)=>x<y?x:y);e.w*=16n+g}}
 }
 const plain=(slots,weight=1)=>({slots:slots.map(([i,h])=>({i,h})),weight});
 const repeated=(i,h,w=1)=>plain(Array(4).fill([i,h]),w);
 const serial=x=>JSON.parse(JSON.stringify(x,(_,v)=>typeof v==="bigint"?v.toString():v));
 return {fresh,evaluate,certify,minimize,update,wealth,explicit,explicitEval,explicitUpdate,plain,repeated,serial,same,check,abs,sum,options,pay,moments};
};
