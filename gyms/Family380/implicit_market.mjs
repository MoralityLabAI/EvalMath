// Exact compressed market partition and utility parity (selected expert groups).
import {solve} from './cell_moments.mjs';
const implicitMarket380=function implicitMarket380(solve){
 const check=(x,m)=>{if(!x)throw Error(m)};
 const ceil2=x=>x>=0n?(x+1n)/2n:x/2n;
 const floor2=x=>-ceil2(-x);
 function options(group,y,history){
  const d=group.pivot?5:4,opts=[{i:d,j:d,c:0n,paySlot:null}];
  if(group.pivot&&group.pivot.level>=history.length)return opts;
  let p=group.pivot;
  for(let i=0;i<4;i++){
    const s=group.slots[i];
    opts.push({i,j:p?4:d,c:-BigInt(s.h)*BigInt(y[s.i])+(p?BigInt(p.h)*BigInt(history[p.level][p.i]):0n),paySlot:s});
  }
  return opts;
 }
 // Twice utility is 2(b_i-b_j)+c. Pair comparison differences of these
 // options always cancel a shared pivot, or one option is the outside.
 function compareRow(a,b,d,strict){
   // a <= b (strict for a tied winner with higher precedence)
   let coef=Array(d+1).fill(0);coef[a.i]++;coef[a.j]--;coef[b.i]--;coef[b.j]++;
   let pos=coef.findIndex((v,i)=>v===1&&i<d),neg=coef.findIndex((v,i)=>v===-1&&i<d);
   // Ignore the zero coordinate; explicitly check no unsupported coefficients.
   check(coef.slice(0,d).every((v,i)=>v===0||i===pos&&v===1||i===neg&&v===-1),"difference comparison");
   return [pos<0?d:pos,neg<0?d:neg,floor2(b.c-a.c-(strict?1n:0n))];
 }
 function partition(cell,opts,order,d,R){
   let pieces=[],total=0n;
   for(let p=0;p<order.length;p++){
     const winner=order[p],o=opts[winner],rows=cell.rows.concat(order.filter(k=>k!==winner).map(k=>compareRow(opts[k],o,d,order.indexOf(k)<p)));
     const r=solve(R,d,rows),mom=r.moments.map(BigInt);
     if(mom[0]===0n)continue;
     pieces.push({rows,w:cell.w,mom,winner:o});total+=mom[0];
   }
   check(total===cell.mom[0],"partition lost/duplicated guesses");return pieces;
 }
 const payoff=(opt,z)=>opt.paySlot?opt.paySlot.h*z[opt.paySlot.i]:0;
 function utility(cell,opts,group,y,history,R){
   const d=group.pivot?5:4,order=opts.map((_,i)=>i);let val=0n,intercept=0n,slope=Array(y.length).fill(0n);
   for(const p of partition(cell,opts,order,d,R)){
      const o=p.winner,C=p.mom[0],M=i=>i===d?0n:p.mom[i+1];
      val+=p.w*(2n*(M(o.i)-M(o.j))+o.c*C);
      if(o.paySlot){slope[o.paySlot.i]-=p.w*BigInt(o.paySlot.h)*C;intercept+=p.w*(2n*(M(o.i)-M(o.j))+(group.pivot?BigInt(group.pivot.h)*BigInt(history[group.pivot.level][group.pivot.i])*C:0n))}
   }
   check(val===intercept+slope.reduce((a,b,i)=>a+b*BigInt(y[i]),0n),"affine receipt");return {val,slope,intercept};
 }
 function update(cell,opts,z,d,R){
   const order=opts.map((_,i)=>i).sort((a,b)=>payoff(opts[a],z)-payoff(opts[b],z)||a-b);
   return partition(cell,opts,order,d,R).map(p=>({rows:p.rows,mom:p.mom,w:p.w*BigInt(16+payoff(p.winner,z))}));
 }
 function fresh(group,R){const d=group.pivot?5:4;return [{rows:[],w:1n,mom:solve(R,d,[]).moments.map(BigInt)}]}
 function enumerate(group,R){const d=group.pivot?5:4,out=[];function go(a){if(a.length===d){out.push({a:a.concat(0),w:1n});return}for(let v=-R;v<=R;v++)go(a.concat(v))}go([]);return out}
 function active(e,opts){let val=opts.map(o=>2n*BigInt(e.a[o.i]-e.a[o.j])+o.c),m=val.reduce((a,b)=>a>b?a:b);return {m,active:opts.filter((_,i)=>val[i]===m)}}
 const groups=[
  {slots:[{i:0,h:1},{i:1,h:-1},{i:0,h:-1},{i:1,h:1}]},
  {slots:[{i:0,h:1},{i:0,h:1},{i:1,h:1},{i:0,h:-1}],pivot:{level:0,i:1,h:-1}},
  {slots:[{i:1,h:-1},{i:0,h:-1},{i:1,h:-1},{i:1,h:1}],pivot:{level:1,i:0,h:1}}
 ];
 const probes=[{y:[1,-2],hist:[],z:[-1,1]},{y:[-3,1],hist:[[1,-1]],z:[1,-1]},{y:[2,3],hist:[[1,-1],[-2,3]],z:[1,1]},{y:[0,-1],hist:[[1,-1],[-2,3]],z:[-1,-1]}];
 let summaries=[],parity=0,maxcells=0;
 for(const R of [1,2]){
  let cells=groups.map(g=>fresh(g,R)),explicit=groups.map(g=>enumerate(g,R));
  for(const probe of probes){let value=0n,expValue=0n,wealth=0n,expWealth=0n,slope=[0n,0n],expSlope=[0n,0n];
   for(let j=0;j<groups.length;j++){let g=groups[j],d=g.pivot?5:4,opts=options(g,probe.y,probe.hist);
    for(const cell of cells[j]){const a=utility(cell,opts,g,probe.y,probe.hist,R);value+=a.val;slope=slope.map((v,i)=>v+a.slope[i]);}
    for(const e of explicit[j]){const a=active(e,opts);expValue+=e.w*a.m;const first=a.active[0];if(first.paySlot)expSlope[first.paySlot.i]-=e.w*BigInt(first.paySlot.h);}
    cells[j]=cells[j].flatMap(c=>update(c,opts,probe.z,d,R));
    for(const e of explicit[j]){let a=active(e,opts);e.w*=BigInt(16+Math.min(...a.active.map(o=>payoff(o,probe.z))));expWealth+=e.w}
    for(const cell of cells[j])wealth+=cell.w*cell.mom[0];
    // Verify per-expert wealth on the original box; exact partition coverage.
    for(const e of explicit[j]){let match=cells[j].filter(c=>c.rows.every(([i,k,b])=>BigInt(e.a[i]-e.a[k])<=b));check(match.length===1&&match[0].w===e.w,"expert wealth parity");parity++}
   }
   check(value===expValue&&wealth===expWealth&&slope.every((v,i)=>v===expSlope[i]),"market aggregate parity");
   let n=cells.reduce((a,b)=>a+b.length,0);maxcells=Math.max(maxcells,n);
   summaries.push({R,level:probe.hist.length,price2:probe.y,experts:explicit.reduce((a,b)=>a+b.length,0),cells:n,value2Scaled:String(value),wealthScaled:String(wealth),slopeScaled:slope.map(String)});
  }
 }
 // Huge-range evaluation, one group. Count plus affine first moments with
 // no enumeration over demand values; the chosen price is not a market minimizer.
 let R=10n**30n,g=groups[0],c=fresh(g,R)[0],y=[1,-2],z=[-1,1],opts=options(g,y,[]);
 let v=utility(c,opts,g,y,[],R),p=update(c,opts,z,4,R);
 check(p.reduce((a,b)=>a+b.mom[0],0n)===c.mom[0],"wide mass");

 // Recursive split/recombine primitive: two internal nodes, one probe each,
 // fixed proposals and labels, a leaf returns its investment unchanged.
 // Paper constants c=1/16384, eta=1/16. This is a primitive check, not a
 // shortened version of the theorem's certified schedule.
 const B=16384n,investment=[];
 for(const R of [1,2]){
   const baseHistory=[[1,-1]],parentProbe={y:[-3,1],hist:baseHistory,z:[1,-1]},childProbe={y:[2,3],hist:baseHistory.concat([[-3,1]]),z:[1,1]};
   let cases=0,regions=0,den=16n*B*B,wealth=0n,explicitWealth=0n;
   for(const group of groups){
     const d=group.pivot?5:4,base=fresh(group,R)[0],po=options(group,parentProbe.y,parentProbe.hist),co=options(group,childProbe.y,childProbe.hist);
     const parent=update(base,po,parentProbe.z,d,R),child=update(base,co,childProbe.z,d,R);
     const combined=[];
     for(const p of parent)for(const c of child){
       const rows=p.rows.concat(c.rows),mom=solve(R,d,rows).moments.map(BigInt);
       if(!mom[0])continue;
       // Retained parent market: (B-1)/B * (16+gp)/16.
       // Child returned share: 1/B * [(B-1)/B*(16+gc)/16 + 1/B].
       const w=(B-1n)*B*p.w+(B-1n)*c.w+16n*base.w;
       combined.push({rows,mom,w});wealth+=w*mom[0];
     }
     check(combined.reduce((s,c)=>s+c.mom[0],0n)===base.mom[0],"recursive partition coverage");
     for(const e of enumerate(group,R)){
       const pg=Math.min(...active(e,po).active.map(o=>payoff(o,parentProbe.z)));
       const cg=Math.min(...active(e,co).active.map(o=>payoff(o,childProbe.z)));
       const expected=(B-1n)*B*BigInt(16+pg)+(B-1n)*BigInt(16+cg)+16n;
       const matches=combined.filter(c=>c.rows.every(([i,j,k])=>BigInt(e.a[i]-e.a[j])<=k));
       check(matches.length===1&&matches[0].w===expected,"recursive exact per-expert parity");
       explicitWealth+=expected;cases++;
     }
     regions+=combined.length;
   }
   check(wealth===explicitWealth,"recursive total parity");
   investment.push({R,experts:cases,cells:regions,common_denominator:String(den),wealth_numerator:String(wealth)});
 }

 return {investment,summaries,per_expert_wealth_checks:parity,max_cells:maxcells,large_range:R.toString(),wide:{experts:c.mom[0].toString(),cells:p.length,value2:v.val.toString(),subgradient2:v.slope.map(String)},scope:"exact utility, lex-first subgradient, worst-tie wealth update for selected structural groups and specified probe history; market optimization and recursive investment not implemented"};
};
console.log(JSON.stringify(implicitMarket380(solve),null,2));
