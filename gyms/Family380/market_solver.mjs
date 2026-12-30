// Exact multidimensional market optimization tests; Node >=18.
import {solve} from './cell_moments.mjs';
import {marketEngine} from './market_engine.mjs';
const verifyMarkets=function verifyMarkets(e){
 const {check,serial}=e, rows=[];
 function run({name,N,R,groups,history,prior=[],bound}){
  R=BigInt(R);bound=BigInt(bound);let cells=e.fresh(R,groups),explicit=e.explicit(Number(R),groups);
  for(let p of prior){let y=p.y.map(BigInt),h=p.history.map(q=>q.map(BigInt));cells=e.update(R,groups,cells,y,h,p.z);e.explicitUpdate(groups,explicit,y,h,p.z)}
  const h=history.map(q=>q.map(BigInt)),m=e.minimize(R,groups,cells,N,h,bound);
  check(m.cert.valid,"global cert "+name);
  let best=null,bestY=null,scanned=0;
  function grid(y){if(y.length===N){let v=e.explicitEval(groups,explicit,y,h);scanned++;if(best===null||v<best){best=v;bestY=y}return}for(let k=-bound;k<=bound;k++)grid(y.concat(k))}
  grid([]);check(m.value===best&&e.same(m.y,bestY),"explicit lex optimum "+name);
  // Independent directional check based on explicit active-option sets.
  for(let j=0;j<3**N;j++){
    let t=j,v=[];for(let k=0;k<N;k++){v.push(t%3-1);t=Math.floor(t/3)}
    let gain=0n;
    for(let k=0;k<groups.length;k++){
      const opts=e.options(groups[k],m.y,h);
      for(let expert of explicit[k]){const util=opts.map(o=>2n*(expert.a[o.i]-expert.a[o.j])+o.c),max=util.reduce((a,b)=>a>b?a:b);
       const worst=opts.filter((_,i)=>util[i]===max).map(o=>e.pay(o,v)).reduce((a,b)=>a<b?a:b);gain+=expert.w*worst}
    }
    check(gain===e.evaluate(R,groups,cells,m.y,h,v).gain&&gain<=0n,"directional gain parity");
  }
  rows.push(serial({name,N,R,experts:explicit.reduce((s,g)=>s+g.length,0),cells:cells.reduce((s,g)=>s+g.length,0),scanned,...m}));
 }
 const groups=[e.repeated(0,1,3),e.repeated(0,-1),e.repeated(1,1),e.repeated(1,-1,2),e.plain([[0,1],[1,-1],[0,-1],[1,1]],2)];
 run({name:"asymmetric-coupled",N:2,R:1,groups,history:[],bound:2});
 const g2=groups.concat([{...e.plain([[0,1],[1,1],[0,-1],[1,-1]]),pivot:{level:0,i:0,h:-1}}]);
 run({name:"pivot-and-wealth-history",N:2,R:1,groups:g2,history:[[1,-1]],prior:[{y:[-1,1],history:[],z:[1,-1]}],bound:4});
 run({name:"larger-range-coupled",N:2,R:2,groups,history:[],bound:4});
 const g3=[e.repeated(0,1,2),e.repeated(0,-1),e.repeated(1,1),e.repeated(1,-1,2),e.repeated(2,1,3),e.repeated(2,-1),e.plain([[0,-1],[1,1],[2,-1],[2,1]],2)];
 run({name:"three-coordinate-coupled",N:3,R:1,groups:g3,history:[],bound:2});
 return {scope:"exact compressed optimizer versus exhaustive explicit half-grid enumeration, independent explicit directional derivatives",rows};
};
console.log(JSON.stringify(verifyMarkets(marketEngine(solve)),null,2));
