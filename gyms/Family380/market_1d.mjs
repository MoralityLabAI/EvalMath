// Specialized exact 1D market minimizer using cell moments and convex binary search.
import {solve} from './cell_moments.mjs';
const oneDimMarket=function oneDimMarket(solve){
 const check=(x,m)=>{if(!x)throw Error(m)};
 // All slots of a structural group repeat a single sign; all four demand guesses
 // are independent. Outside utility is zero. Two groups may have different
 // positive uniform per-expert wealth. Prices k are doubled.
 const ceil2=x=>x>=0n?(x+1n)/2n:x/2n;
 const floor2=x=>-ceil2(-x);
 function aggregate(R,k,h){
  const d=4;let value=0n,positive=0n,total=0n,zero=0n;
  for(let winner=0;winner<4;winner++){
   // first maximum demand index; tie on earlier position excluded.
   let rows=[];for(let i=0;i<4;i++)if(i!==winner)rows.push([i,winner,i<winner?-1n:0n]);
   let bound=floor2(BigInt(h)*k); // 2b > h*k
   const q=solve(R,d,rows.concat([[d,winner,-bound-1n]])).moments.map(BigInt);
   value+=2n*q[winner+1]-BigInt(h)*k*q[0];positive+=q[0];
   if((BigInt(h)*k)%2n===0n)zero+=BigInt(solve(R,d,rows.concat([[winner,d,bound],[d,winner,-bound]])).moments[0]);
   total+=BigInt(solve(R,d,rows).moments[0]);
  }
  check(total===(2n*R+1n)**4n,"partition");return {value,positive,zero,total};
 }
 function minimize(R,wplus,wminus){
  const cache=new Map(),get=k=>{let key=k.toString();if(!cache.has(key)){let p=aggregate(R,k,1),m=aggregate(R,k,-1);cache.set(key,{value:wplus*p.value+wminus*m.value,p,m})}return cache.get(key)};
  let lo=-2n*R,hi=2n*R,steps=0;
  // Convex function sampled on doubled integer grid. Breakpoints actually
  // integral in undoubled prices for this specialization.
  while(lo<hi){let mid=lo+(hi-lo)/2n;if(get(mid).value<=get(mid+1n).value)hi=mid;else lo=mid+1n;steps++}
  let k=lo,{value,p,m}=get(k);
  check(k===-2n*R||get(k-1n).value>value,"leftmost optimal");
  check(k===2n*R||get(k+1n).value>=value,"right optimal");
  // Check directional derivatives / worst ties for both sign labels.
  // Positive utility gets h*z; zero tie gives min(0,h*z); negative inactive gives 0.
  const gp=wplus*p.positive-wminus*(m.positive+m.zero),
        gm=wminus*m.positive-wplus*(p.positive+p.zero);
  check(gp<=0n&&gm<=0n,"simultaneous market gain bound");
  return {price2:k.toString(),utility2:value.toString(),steps,objective_evaluations:cache.size,gain_plus:gp.toString(),gain_minus:gm.toString(),experts:(2n*(2n*R+1n)**4n).toString()};
 }
 let checks=0,rows=[];
 // Independent explicit enumeration over small domains, full half-grid.
 for(let R=1n;R<=2n;R++)for(let a=1n;a<=3n;a++){
  let b=4n-a,r=minimize(R,a,b),best=null,price=0n;
  let maxima=[];function e(v){if(v.length===4){maxima.push(v.reduce((x,y)=>x>y?x:y));return}for(let j=-R;j<=R;j++)e(v.concat(j))}e([]);
  for(let k=-2n*R;k<=2n*R;k++){let val=0n;for(const m of maxima){let p=2n*m-k,q=2n*m+k;if(p>0n)val+=a*p;if(q>0n)val+=b*q}if(best===null||val<best){best=val;price=k}}
  check(r.price2===String(price)&&r.utility2===String(best),"explicit minimum");checks++;rows.push({R:String(R),weights:[String(a),String(b)],...r});
 }
 let wide=minimize(10n**30n,3n,1n);
 return {scope:"specialized exact 1D two-group market with repeated slots and group-uniform weights; no general minimizer or recursion",checks,rows,wide};
};
console.log(JSON.stringify(oneDimMarket(solve),null,2));
