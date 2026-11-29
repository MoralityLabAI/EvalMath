// Analytically scaled interior-hole slice workload for cache amortization.
export const denseReuse=function denseReuse(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)},contains=(a,k)=>a.some(([l,u])=>l<=k&&k<=u);
 const rows=[];
 for(let R of [16n,1024n,10n**30n]){
  const C=R/2n,X=2n*R+C+1n,tr=[];
  for(let x of [-X,X])for(let y of [-2n*R,2n*R])tr.push({numerators:[x,y],denominator:1n,label:[x<0n?1:-1,y<0n?-1:1]});
  const q={numerators:[0n,0n],denominator:2n},expected=[[-2n*R,-2n*C],[2n*C,2n*R]],r=G.sliceIntervals(2,R,tr,q,0,-2n*R,2n*R);
  ck(r.status==="complete"&&r.safe.length===2&&r.safe.every(([l,u],i)=>l===expected[i][0]&&u===expected[i][1]),"range-scaled analytic partition");
  const witness=[R-C,R-C,null,R];ck(tr.every(t=>S.compatible(witness,t,t.label)),"analytic witness");
  // Forty alternating safe and unsafe, distinct within each class when possible.
  let K=[];for(let t=0n;t<20n;t++){
   let s=t%2n===0n?-1n:1n;
   K.push(s*(2n*C+(t/2n)*(2n*R-2n*C)/9n));
   K.push(-2n*C+1n+t*(4n*C-2n)/19n)
  }
  // Point, eager, and identical lazy promotion rule with a fixed transcript.
  for(let arm of ["point","eager","lazy"]){
   let stats={nodes:0,relaxations:0,anchor_relaxations:0,calls:0,interval_calls:0,hits:0,promotions:0,unknown:0,positive_checks:0},cache=[],points=new Set(),spent=0,attempted=false;
   function count(p,interval=false){stats.nodes+=p.stats.nodes;stats.relaxations+=p.stats.relaxations;stats.anchor_relaxations+=p.stats.anchor_relaxations??0;if(interval)stats.interval_calls++;else stats.calls++}
   for(let k of K){
    let val;
    if(arm!=="point"&&contains(cache,k)){stats.hits++;val=true}
    else{
     if((arm==="eager"&&!attempted)||(arm==="lazy"&&!attempted&&points.size>=2&&spent>0)){
      attempted=true;let cap=arm==="eager"?10000:Math.min(10000,spent);
      let z=G.sliceIntervals(2,R,tr,q,0,-2n*R,2n*R,{nodeCap:cap});count(z,true);if(arm==="lazy")stats.promotions++;
      if(z.status==="complete"){cache.push(...z.safe);val=contains(z.safe,k)}
      else stats.unknown++;
     }
     // This workload uses only positive certificates in cache, just like
     // the adaptive policy (unsafe facts can be invalidated by later replies).
     if(val===undefined){let z=G.dominance(2,R,tr,{numerators:[k,0n],denominator:2n},[0]);count(z);ck(z.status!=="unknown","point cap");
       val=z.status==="certified";if(val){stats.positive_checks++;if(arm!=="point")cache.push([k,k]);points.add(String(k));spent+=z.stats.nodes}
     }
    }
    ck(val===contains(expected,k),"workload answer");
   }
   rows.push({R,arm,queries:K.length,unique_prices:new Set(K.map(String)).size,stats});
  }
 }
 return G.serialize({scope:"analytic safe-region workload with one fixed transcript, 40 alternating safe/unsafe prices, positive cache only; not an oracle-policy or native model benchmark",rows});
};
