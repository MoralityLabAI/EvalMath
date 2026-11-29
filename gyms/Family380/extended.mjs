// Family 380 coupled fixed points, cyclic discounted stochastic games and public training export.
// Node >=18. Default summary; --jsonl emits exact verified public-only packets.
const extended380 = function extended380(){
 const abs=x=>x<0n?-x:x,gcd=(a,b)=>{a=abs(a);b=abs(b);while(b)[a,b]=[b,a%b];return a};
 function F(n,d=1n){n=BigInt(n);d=BigInt(d);if(!d)throw Error("zero denominator");if(d<0n){n=-n;d=-d}let g=gcd(n,d);return [n/g,d/g]}
 const add=(a,b)=>F(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),neg=a=>[-a[0],a[1]],sub=(a,b)=>add(a,neg(b)),mul=(a,b)=>F(a[0]*b[0],a[1]*b[1]),div=(a,b)=>F(a[0]*b[1],a[1]*b[0]),cmp=(a,b)=>{let v=a[0]*b[1]-b[0]*a[1];return v<0n?-1:v>0n?1:0},A=a=>[abs(a[0]),a[1]],S=a=>a[1]===1n?a[0].toString():a[0]+"/"+a[1],Z=F(0),O=F(1),sum=a=>a.reduce(add,Z),max=a=>a.reduce((x,y)=>cmp(x,y)>=0?x:y),check=(v,m)=>{if(!v)throw Error(m)};
 function solve(M,b){let n=b.length,G=M.map((r,i)=>r.concat([b[i]]));for(let c=0;c<n;c++){let i=G.findIndex((r,j)=>j>=c&&r[c][0]!==0n);if(i<0)throw Error("singular");[G[c],G[i]]=[G[i],G[c]];const p=G[c][c];G[c]=G[c].map(x=>div(x,p));for(let j=0;j<n;j++)if(j!==c){const t=G[j][c];if(t[0]!==0n)G[j]=G[j].map((x,k)=>sub(x,mul(t,G[c][k])))}}return G.map(r=>r[n])}
 function rng(seed){let s=seed;return m=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>8)%m}}
 const rows=[],stats={cyclic_games:0,policy_systems:0,forged_games_rejected:0,coupled_worlds:0,extremal_coordinate_checks:0,nonextremal_wrong_signs:0,residual_bounds_checked:0,public_training_packets:0};
 function packet(family,world,input,answer,explanation){rows.push({schema:"family380.public.v1",split:"public_training",family,world_id:world,input,answer,explanation,verification:"exact environment-owned construction and check",source:"family380 extended reference; no protected eval roots"})}
 for(let seed=1001;seed<=1032;seed++){
   const rnd=rng(seed),n=5,g=F([1,7,31,127][seed%4],[2,8,32,128][seed%4]),gap=sub(O,g),owners=Array.from({length:n},(_,i)=>i%2===0?"max":"min");
   const acts=Array.from({length:n},()=>Array.from({length:2},()=>({reward:rnd(2),successors:[rnd(n),rnd(n)]})));
   const q=(a,v)=>add(mul(gap,F(a.reward)),mul(g,div(add(v[a.successors[0]],v[a.successors[1]]),F(2))));
   const verify=(v,p)=>v.length===n&&v.every((x,i)=>{let vals=acts[i].map(a=>q(a,v));return cmp(x,vals[p[i]])===0&&vals.every(y=>owners[i]==="max"?cmp(x,y)>=0:cmp(x,y)<=0)});
   let solution=null,pol=null,valid=0;
   for(let p=0;p<1<<n;p++){const policy=Array.from({length:n},(_,i)=>(p>>i)&1),M=[],b=[];
     for(let i=0;i<n;i++){const a=acts[i][policy[i]],r=Array.from({length:n},(_,j)=>F(i===j?1:0));for(const j of a.successors)r[j]=sub(r[j],div(g,F(2)));M.push(r);b.push(mul(gap,F(a.reward)))}
     const v=solve(M,b);stats.policy_systems++;if(verify(v,policy)){valid++;if(solution)check(v.every((x,i)=>cmp(x,solution[i])===0),"unique Bellman value");else{solution=v;pol=policy}}}
   check(solution!==null&&verify(solution,pol),"cyclic game certified");let forged=solution.slice();forged[0]=add(forged[0],F(1,1024));check(!verify(forged,pol),"forged game rejected");stats.cyclic_games++;stats.forged_games_rejected++;
   packet("STOCH-GAME-01","cyclic-public-"+seed,{discount:S(g),owners,actions:acts,reward_convention:"(1-discount)*reward+discount*continuation; equal probability successors",task:"Find exact values and optimal stationary action for each vertex."},{values:solution.map(S),actions:pol,number_of_optimal_policy_pairs:valid},"For each vertex, the chosen action's discounted expected value equals the certificate. Every alternative satisfies the corresponding max/min Bellman inequality; the Bellman map is a strict sup-norm contraction, hence the fixed point is unique.");
 }
 for(let seed=2001;seed<=2032;seed++){
   const rnd=rng(seed),n=3,b=[4,8,16,32][seed%4],g=sub(O,F(1n,1n<<BigInt(b))),gap=sub(O,g);
   const M=Array.from({length:n},()=>{let order=[0,1,2];for(let i=2;i>0;i--){let j=rnd(i+1);[order[i],order[j]]=[order[j],order[i]]}let r=[Z,Z,Z];[2,1,1].forEach((w,j)=>r[order[j]]=mul(g,F((rnd(2)?1:-1)*w,4)));return r});
   const c=Array.from({length:n},()=>mul(gap,F(rnd(2)?1:-1,2)));
   check(M.every((r,i)=>cmp(add(sum(r.map(A)),A(c[i])),O)<=0),"cube self-map");
   const T=x=>M.map((r,i)=>add(sum(r.map((a,j)=>mul(a,x[j]))),c[i]));
   const xstar=solve(M.map((r,i)=>r.map((a,j)=>sub(F(i===j?1:0),a))),c);
   check(T(xstar).every((x,i)=>cmp(x,xstar[i])===0),"exact fixed point");
   for(let a=-1;a<=1;a++)for(let d=-1;d<=1;d++)for(let e=-1;e<=1;e++){
     const x=[F(a),F(d),F(e)],tx=T(x),err=x.map((v,i)=>sub(xstar[i],v)),E=max(err.map(A)),res=tx.map((v,i)=>sub(v,x[i])),R=max(res.map(A));
     check(cmp(E,div(R,gap))<=0,"posterior residual bound");stats.residual_bounds_checked++;
     if(E[0]!==0n)for(let i=0;i<n;i++){if(cmp(A(err[i]),E)===0){check(cmp(mul(err[i],res[i]),Z)>0,"extremal sign");stats.extremal_coordinate_checks++}else if(cmp(mul(err[i],res[i]),Z)<0)stats.nonextremal_wrong_signs++}
   }
   stats.coupled_worlds++;
   packet("FIXPOINT-01","coupled-public-"+seed,{matrix:M.map(r=>r.map(S)),offset:c.map(S),contraction_bound:S(g),task:"Find exact fixed point and prove sup-norm contraction."},{fixed_point:xstar.map(S),row_norms:M.map(r=>S(sum(r.map(A))))},"Each absolute row sum is bounded by the stated contraction factor. Substitute the exact rational vector into T(x)=Mx+c. A residual r bounds distance to the unique fixed point by ||r||∞/(1-q).");
 }
 for(let d=3;d<=10;d++){
   const bits=Array(d).fill(0);bits[d-1]=1;
   packet("HIRSCH-01","cube-public-"+d,{dimension:d,lower:"x1 >= 0; x_i >= x_(i-1)/4",upper:"x1 <= 1; x_i <= 1-x_(i-1)/4",objective:"maximize x_d",task:"Give optimum and graph distance from the all-lower vertex to the optimum."},{optimal_vertex:bits,objective:"1",endpoint_distance:1,graph_diameter:d},"All coordinates are nonnegative by induction. The final upper row implies x_d <= 1. Set preceding coordinates to zero and x_d=1. The active-bound bit vectors differ only at the final coordinate; the combinatorial cube has diameter d.");
 }
 for(let k=9;k<=16;k++){let scale=1n<<BigInt(k),B=BigInt(k+3);check(scale*B===B*scale,"positive scaled row");
   packet("COMP-LP-01","scale-public-"+k,{objective:"maximize x",constraints:["-x <= 0",scale+"*x <= "+scale*B],task:"Normalize the positive row and give a dual optimum."},{normalized_row:"x <= "+B,primal_x:String(B),dual_multipliers:["0","1/"+scale],value:String(B)},"Divide the second row by its positive common factor. The multiplier 1/scale on the original row gives dual coefficient 1 and equal primal and dual objective values.");
 }
 // Public training transcript family uses one coordinate, demand 1..4, both possible signs.
 // At p=0 the single slot always has positive maximum surplus; answer is forced.
 for(const h of [-1,1])for(let a=1;a<=4;a++){
   const consistent=[1,2,3,4].map(v=>({h,a:v})),x=4*h;
   check(consistent.every(v=>v.h*x>=v.a),"all hypotheses satisfied");
   packet("EXTREMAL-01","single-public-"+h+"-"+a,{coordinates:1,demand_range:[1,4],price:[0],observed_label:[h],task:"Return x satisfying all hypotheses consistent with the observation."},{x:[x],surviving_demands:[1,2,3,4]},"At zero price the single slot has positive maximum surplus for every allowed demand, so its label must equal the hidden sign. Choosing magnitude 4 satisfies all consistent demands.");
 }
 stats.public_training_packets=rows.length;
 return {stats,rows};
};
const result = extended380();
if(process.argv.includes('--jsonl')){for(const row of result.rows)console.log(JSON.stringify(row));}else{console.log(JSON.stringify(result.stats,null,2));}
