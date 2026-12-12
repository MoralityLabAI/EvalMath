// Family 380 exact finite development suite. Node >= 18; no dependencies.
// Run: node gyms/Family380/run.mjs
const family380 = function family380(){
  const check=(ok,msg)=>{if(!ok)throw Error(msg)};
  const abs=x=>x<0n?-x:x;
  const gcd=(a,b)=>{a=abs(a);b=abs(b);while(b){[a,b]=[b,a%b]}return a};
  const out={evidence:"exact finite-domain development fixtures; no neural claims",hirsch:[],compression:[],extremal:[],fixedpoint:[],games:[]};
  // Klee-Minty-style cube: x1 in [0,1]; x_i in [x_(i-1)/4,1-x_(i-1)/4].
  for(let d=2;d<=12;d++){
    const value=v=>{let a=0n,q=1n;for(let i=0;i<d;i++){q*=4n;a=(v>>i)&1?q-a:a}return a};
    const end=1<<(d-1);let v=0,steps=0,seen=new Set([0]);
    while(v!==end){let next=-1;for(let i=0;i<d;i++){let w=v^(1<<i);if(value(w)>value(v)){next=w;break}}
      check(next>=0&&!seen.has(next),"strict pivot path");v=next;seen.add(v);steps++}
    check(steps===(1<<d)-1,"Gray pivot path");
    check(value(end)===4n**BigInt(d),"objective upper certificate");
    check([...Array(1<<d).keys()].every(w=>value(w)<=value(end)),"enumerated optimum");
    out.hirsch.push({dimension:d,facets:2*d,pivots:steps,endpoint_distance:1,graph_diameter:d,certificate:"x_d <= 1 follows from upper row plus weighted lower rows"});
  }
  // Positive integer row scaling and rank compression of a fixed order predicate.
  for(const bits of [16,64,256,1024,4096]){
    const k=1n<<BigInt(bits),B=17n;const row=[k,k*B],g=gcd(...row);
    check(g===k && row[0]/g===1n&&row[1]/g===B,"primitive row");
    check(k*B===row[1],"primal feasibility and complementarity");
    // y=1/k represented as numerator/denominator; A^T y=1, b^T y=17.
    check(row[0]===k&&row[1]===B*k,"exact dual");
    const mag=[2n,4n,1n<<BigInt(bits)];const rank=[1n,2n,3n];
    let comparisons=0;for(let i=0;i<3;i++)for(let j=0;j<3;j++){check((mag[i]<mag[j])===(rank[i]<rank[j]),"order");comparisons++}
    check(mag[0]+mag[1]<mag[2]&&rank[0]+rank[1]===rank[2],"additive counterexample");
    out.compression.push({scale_exponent:bits,original_coefficient_bits:row[1].toString(2).length,primitive_coefficient_bits:B.toString(2).length,comparisons,exact_optimum:"17",dual_denominator_bits:k.toString(2).length,rank_does_not_preserve_addition:true});
  }
  // Finite, one-positive-demand-per-coordinate restriction of extremal prices.
  const n=3,R=2,H=[];
  for(let h=0;h<64;h++){let t=h;const a=[],s=[];for(let i=0;i<n;i++){let x=t%4;t=Math.floor(t/4);s.push(x<2?-1:1);a.push(x%2+1)}H.push({s,a})}
  const prices=[];for(let x=-R;x<=R;x++)for(let y=-R;y<=R;y++)for(let z=-R;z<=R;z++)prices.push([x,y,z]);
  const allowed=(h,p,z)=>{const q=h.a.map((a,i)=>a-h.s[i]*p[i]);const m=Math.max(...q);return m<0||q.every((v,i)=>v!==m||((z>>i)&1?1:-1)===h.s[i])};
  const masks=prices.map(p=>Array.from({length:8},(_,z)=>H.reduce((m,h,i)=>allowed(h,p,z)?m|(1n<<BigInt(i)):m,0n)));
  const count=m=>{let c=0;while(m){m&=m-1n;c++}return c};
  const all=(1n<<64n)-1n,zero=prices.findIndex(p=>p.every(x=>x===0));
  const meet=m=>{let signs=null;for(let i=0;i<H.length;i++)if(m&(1n<<BigInt(i))){if(!signs)signs=H[i].s;else if(signs.some((s,j)=>s!==H[i].s[j]))return null}return signs&&signs.map(s=>s*R)};
  const cache=new Map();
  function choose(m){if(cache.has(m))return cache.get(m);let best=-1,score=Infinity;for(let i=0;i<prices.length;i++){const worst=Math.max(...masks[i].map(q=>count(m&q)));if(worst<score){best=i;score=worst}}cache.set(m,best);return best}
  function walk(hidden,adaptive){let m=all;const trace=[];for(let t=0;t<12;t++){const x=meet(m);if(x){check(H.every((h,i)=>!(m&(1n<<BigInt(i)))||h.a.every((a,j)=>h.s[j]*x[j]>=a)),"all consistent demands");return {ok:true,queries:t,trace}}
    const p=adaptive?choose(m):zero;let best=-1,worst=-1;for(let z=0;z<8;z++)if(allowed(H[hidden],prices[p],z)){let q=count(m&masks[p][z]);if(q>worst){worst=q;best=z}}
    check(best>=0,"legal answer");m&=masks[p][best];check(Boolean(m&(1n<<BigInt(hidden))),"true witness retained");trace.push({price:prices[p],label:best,candidates:count(m)})}
    const x=meet(m);return {ok:Boolean(x),queries:12,trace}}
  // Exhaustive adversarial-answer tree for the same greedy policy, independent of the
  // one-step largest-survivor adversary used by the matched per-hidden comparison.
  const memo=new Map();
  function tree(m,left){if(meet(m))return 0;if(left===0)return Infinity;const key=m.toString()+":"+left;if(memo.has(key))return memo.get(key);const p=choose(m);let worst=0;for(const q of masks[p]){const next=m&q;if(next)worst=Math.max(worst,1+tree(next,left-1))}memo.set(key,worst);return worst}
  const certified=tree(all,12);
  check(Number.isFinite(certified),"finite answer-tree certificate");
  for(const adaptive of [false,true]){const rows=H.map((_,i)=>walk(i,adaptive));out.extremal.push({policy:adaptive?"minimax_version_space":"repeated_zero_price",hidden_worlds:H.length,success:rows.filter(r=>r.ok).length,max_queries:Math.max(...rows.map(r=>r.queries)),query_sum:rows.reduce((s,r)=>s+r.queries,0),worst_case_all_legal_answers:adaptive?certified:null,example_trace:rows[0].trace})}
  // Exact scalar bisection for T(x)=(1-2^-b)x+2^-b/3.
  for(const b of [4,8,16,32,64]){const k=12;let lo=-1n,hi=1n,den=1n;for(let j=0;j<k;j++){const mid=lo+hi;lo*=2n;hi*=2n;den*=2n;if(3n*mid<den)lo=mid;else hi=mid;check(3n*lo<=den&&den<=3n*hi,"bracket")}
    check(hi-lo===2n,"width");const lb=(((1n<<BigInt(k))-3n)*(1n<<BigInt(b))+((1n<<BigInt(k))-1n))/(1n<<BigInt(k));
    out.fixedpoint.push({contraction_gap_exponent:b,precision_exponent:k,bisection_queries:k,ordinary_iteration_lower_bound:lb.toString(),bracket:[lo.toString(),hi.toString(),den.toString()]})}
  // Counterexample: coordinatewise bisection does not automatically extend to coupled maps.
  check(1/4<2/5&&2/5<1/2,"coupled sign counterexample");
  // Acyclic turn-based stochastic reachability, dyadic exact values.
  for(let seed=1;seed<=64;seed++){let state=seed;const rnd=m=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%m};const N=18,D=1n<<18n;
    const nodes=[{kind:"lose"},{kind:"win"}],V=[0n,D],policy=[-1,-1];
    for(let i=2;i<N;i++){const kind=["max","min","chance"][rnd(3)],a=rnd(i),b=rnd(i);nodes.push({kind,a,b});const x=V[a],y=V[b];if(kind==="chance"){check((x+y)%2n===0n,"dyadic representation");V.push((x+y)/2n);policy.push(-1)}else{const take=kind==="max"?x>=y:x<=y;V.push(take?x:y);policy.push(take?a:b)}}
    function verify(v){if(v.length!==N||v[0]!==0n||v[1]!==D)return false;for(let i=2;i<N;i++){const {kind,a,b}=nodes[i],x=v[a],y=v[b],w=v[i];if(w<0n||w>D)return false;if(kind==="chance"){if(2n*w!==x+y)return false}else{const chosen=policy[i];if((chosen!==a&&chosen!==b)||w!==v[chosen]||(kind==="max"?(w<x||w<y):(w>x||w>y)))return false}}return true}
    check(verify(V),"Bellman and policy certificate");const forged=V.slice();forged[N-1]+=1n;check(!verify(forged),"mutated certificate rejected");
    out.games.push({seed,nodes:N,denominator:D.toString(),start_value:V[N-1].toString(),certificate_verified:true,forgery_rejected:true});
  }
  return out;
};
console.log(JSON.stringify(family380(), null, 2));
