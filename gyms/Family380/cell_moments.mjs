// Exact constant-dimensional integer cell counts and first moments, upstream prices.tex.
// Node >=18; input constraints x_i - x_j <= c, special index d denotes zero.
const cellMoments380 = function cellMoments380(){
const abs=x=>x<0n?-x:x,gcd=(a,b)=>{a=abs(a);b=abs(b);while(b)[a,b]=[b,a%b];return a};
const F=(n,d=1n)=>{n=BigInt(n);d=BigInt(d);if(d<0n){n=-n;d=-d}if(!d)throw Error("zero denominator");let g=gcd(n,d);return [n/g,d/g]};
const add=(a,b)=>F(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),mul=(a,b)=>F(a[0]*b[0],a[1]*b[1]),zero=F(0),one=F(1),check=(b,m)=>{if(!b)throw Error(m)};
const binom=(n,k)=>{let v=1n;for(let i=1;i<=k;i++)v=v*BigInt(n-i+1)/BigInt(i);return v};
// S_p(t+1)-S_p(t)=t^p for every integer t, including negative t.
const powers=[[zero,one]];
for(let p=1;p<=6;p++){let a=Array.from({length:p+2},()=>zero);a[p+1]=one;for(let k=0;k<p;k++)for(let j=0;j<powers[k].length;j++)a[j]=add(a[j],mul(F(-binom(p+1,k)),powers[k][j]));powers.push(a.map(x=>mul(x,F(1,p+1))))}
function solve(R,d,rows){
 R=BigInt(R);if(R<0n||!Number.isInteger(d)||d<1||d>5)throw Error("range/dimension");
 let nodes=Array.from({length:d+1},(_,i)=>i),base=Array.from({length:d+1},(_,i)=>Array.from({length:d+1},(_,j)=>i===j?0n:(i===d||j===d)?R:2n*R));
 const stats={recursive_calls:0,feasible_regions:0,eliminated_bounds:0};
 function put(A,i,j,c){c=BigInt(c);if(c<A[i][j])A[i][j]=c}
 for(const [i,j,c] of rows){if(!nodes.includes(i)||!nodes.includes(j))throw Error("invalid row");put(base,i,j,c)}
 function closure(A,n){for(const k of n)for(const i of n)for(const j of n)if(A[i][k]+A[k][j]<A[i][j])A[i][j]=A[i][k]+A[k][j];return n.every(i=>A[i][i]>=0n)}
 const empty=()=>Array.from({length:d+1},()=>zero);
 if(!closure(base,nodes))return {moments:empty().map(x=>x[0].toString()),stats};
 const key=a=>a.join(",");
 const exps=k=>k.split(",").map(Number);
 function term(p,e,c){if(c[0]===0n)return;let k=key(e),v=add(p.get(k)||zero,c);if(v[0])p.set(k,v);else p.delete(k)}
 function polynomial(i){const p=new Map(),e=Array(d).fill(0);if(i>=0)e[i]=1;term(p,e,one);return p}
 const initial=[polynomial(-1),...Array.from({length:d},(_,i)=>polynomial(i))];
 function le(A,a,b,strict=false){put(A,a[0],b[0],b[1]-a[1]-(strict?1n:0n))}
 function integrate(p,k,L,U){
   const out=new Map();
   for(const [s,coef] of p){const e=exps(s),power=e[k];e[k]=0;
     for(const [bound,sign] of [[[U[0],U[1]+1n],1n],[L,-1n]]){
       const [v,c]=bound;
       for(let j=0;j<powers[power].length;j++){const q=powers[power][j];if(!q[0])continue;
        if(v===d){term(out,e,mul(coef,mul(q,F(sign*c**BigInt(j)))));continue}
        for(let t=0;t<=j;t++){let a=e.slice();a[v]+=t;term(out,a,mul(coef,mul(q,F(sign*binom(j,t)*c**BigInt(j-t)))))}
       }
     }
   }
   return out;
 }
 function recur(A,active,polys){
  stats.recursive_calls++;
  if(active.length===1){stats.feasible_regions++;let k=key(Array(d).fill(0));return polys.map(p=>p.get(k)||zero)}
  const k=active[0],remaining=active.slice(1);
  let lo=remaining.map(i=>[i,-A[i][k]]),hi=remaining.map(i=>[i,A[k][i]]);
  // Delete globally dominated bounds using the closed difference matrix.
  function prune(B,isLower){return B.filter((a,i)=>!B.some((b,j)=>{if(i===j)return false;const ab=A[a[0]][b[0]]+a[1]-b[1],ba=A[b[0]][a[0]]+b[1]-a[1];const dominates=isLower?ab<=0n:ba<=0n,reverse=isLower?ba<=0n:ab<=0n;return dominates&&(!reverse||j<i)}))}
  lo=prune(lo,true);hi=prune(hi,false);
  stats.eliminated_bounds+=lo.length+hi.length;
  let total=empty();
  // Partition remaining integer points by first maximizing lower and first
  // minimizing upper bound. Strict inequalities become integer <= c-1.
  for(let l=0;l<lo.length;l++)for(let u=0;u<hi.length;u++){
   let B=A.map(r=>r.slice());
   for(let j=0;j<lo.length;j++)if(j!==l)le(B,lo[j],lo[l],j<l);
   for(let j=0;j<hi.length;j++)if(j!==u)le(B,hi[u],hi[j],j<u);
   le(B,lo[l],hi[u]);
   if(!closure(B,remaining))continue;
   const next=polys.map(p=>integrate(p,k,lo[l],hi[u]));
   const val=recur(B,remaining,next);total=total.map((x,i)=>add(x,val[i]));
  }
  return total;
 }
 let ans=recur(base,nodes,initial);check(ans.every(x=>x[1]===1n),"integral moments");return {moments:ans.map(x=>x[0].toString()),stats};
}
function explicit(R,d,rows){let moments=Array(d+1).fill(0n);function walk(x){if(x.length===d){let y=x.concat(0);if(rows.every(([i,j,c])=>y[i]-y[j]<=Number(c))){moments[0]++;for(let i=0;i<d;i++)moments[i+1]+=BigInt(x[i])}return}for(let v=-R;v<=R;v++)walk(x.concat(v))}walk([]);return moments.map(String)}
function tests(){
let s=137;const rnd=m=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>8)%m};
let tests=0,nonempty=0,maxcalls=0;
for(let d=1;d<=5;d++)for(let trial=0;trial<24;trial++){let R=2,rows=[],w=Array.from({length:d},()=>rnd(5)-2).concat(0);for(let k=0;k<7;k++){let i=rnd(d+1),j=rnd(d+1);rows.push([i,j,trial<12?rnd(9)-4:w[i]-w[j]+rnd(3)])}let q=solve(R,d,rows);check(JSON.stringify(q.moments)===JSON.stringify(explicit(R,d,rows)),"brute parity "+JSON.stringify({d,rows,q}));tests++;if(q.moments[0]!=="0")nonempty++;maxcalls=Math.max(maxcalls,q.stats.recursive_calls)}
const R=10n**30n;
const wide=solve(R,5,[]);check(wide.moments[0]===String((2n*R+1n)**5n),"wide count");check(wide.moments.slice(1).every(x=>x==="0"),"wide symmetry");
const chain=Array.from({length:4},(_,i)=>[i,i+1,0]);
const ordered=solve(R,5,chain);
let n=2n*R+1n,expect=1n;for(let i=0n;i<5n;i++)expect*=n+i;expect/=120n;
check(ordered.moments[0]===String(expect),"ordered count");check(ordered.moments.slice(1).reduce((a,b)=>a+BigInt(b),0n)===0n,"ordered symmetry");
return {tests,nonempty,maxcalls,large_range:R.toString(),wide,ordered};
}
return {tests,solve,explicit};
};
export const {solve,explicit,tests}=cellMoments380();
if(process.argv[1] && import.meta.url.endsWith('/'+process.argv[1].split('/').at(-1)))console.log(JSON.stringify(tests(),null,2));
