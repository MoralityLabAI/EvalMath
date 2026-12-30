// Analytically checked multi-focus region and nuisance-price transport fixtures.
export const structuredRegions=function structuredRegions(G,S){
 const ck=(v,m)=>{if(!v)throw Error(m)},abs=x=>x<0n?-x:x,contains=(b,x)=>x.every((v,k)=>b.lo[k]<=v&&v<=b.hi[k]),volume=b=>b.lo.reduce((s,l,k)=>s*(b.hi[k]-l+1n),1n);
 const rows=[];
 for(const [N,R] of [[3,2n],[3,16n],[3,10n**30n],[4,16n]]){
  const d=N-1,focus=Array.from({length:d},(_,i)=>i),C=focus.map(i=>R/BigInt(2+i)),tr=[];
  // All other focus prices are 0. At each anchor's bad observation its
  // surplus is at least R, so no other zero-price coordinate can dominate.
  for(let i of focus){const X=2n*R+C[i]+1n;for(let a of [-1n,1n])for(let b of [-1n,1n]){
   const p=Array(N).fill(0n),z=Array(N).fill(1);p[i]=a*X;p[d]=b*2n*R;z[i]=Number(-a);z[d]=Number(b);tr.push({numerators:p,denominator:1n,label:z});
  }}
  const F=G.anchorFrontier(N,R,tr,{focus,nodeCap:100000});
  ck(F.status==="complete","structured frontier cap");
  const U=G.anchorFrontier(N,R,tr,{nodeCap:100000});
  ck(U.status==="complete","universal structured frontier cap");
  let checkRows=[];
  for(let p of [0n,R/4n,-R/4n,R]){
   let q={numerators:Array(d).fill(0n).concat(p),denominator:1n},lo=focus.map(()=>-R),hi=focus.map(()=>R),b=G.frontierBoxes(F,q,focus,lo,hi),u=G.frontierBoxes(U,q,focus,lo,hi);
   ck(b.status==="complete"&&u.status==="complete","structured box cap");
   // The union of nuisance-anchor violations is the central open box
   // |x_i| < C_i + |p|. Clip integer bounds to [-R,R].
   const L=C.map(c=>{let x=1n-c-abs(p);return x>-R?x:-R}),H=C.map(c=>{let x=c+abs(p)-1n;return x<R?x:R});
   const inner=L.some((l,i)=>l>H[i])?0n:volume({lo:L,hi:H}),expected=(2n*R+1n)**BigInt(d)-inner;
   for(let result of [b,u]){
    ck(result.safe.reduce((s,x)=>s+volume(x),0n)===expected,"safe volume");
    for(let i=0;i<result.safe.length;i++){
      let a=result.safe[i];ck(inner===0n||a.lo.some((v,k)=>v>H[k]||a.hi[k]<L[k]),"safe box intersects unsafe");
      for(let j=0;j<i;j++){let c=result.safe[j];ck(a.lo.some((v,k)=>v>c.hi[k]||c.lo[k]>a.hi[k]),"safe overlap")}
    }
    for(const a of result.unsafe)ck(a.lo.every((l,i)=>l>=L[i]&&a.hi[i]<=H[i]),"unsafe box outside analytic region");
   }
   // Independent explicit witness establishes the entire inner box:
   // nuisance sign opposite p, all focus demands R-C_i.
   const witness=focus.flatMap(i=>[R-C[i],R-C[i]]).concat(p>=0n?[R,null]:[null,R]);
   ck(tr.every(t=>S.compatible(witness,t,t.label)),"analytic witness inconsistent");
   let tested=0;
   // Boundary/center Cartesian samples rather than enumerate huge R.
   function walk(a){if(a.length===d){let Q={numerators:a.concat(p),denominator:1n},bad=a.every((x,i)=>abs(x)<C[i]+abs(p));
      ck(G.frontierPoint(U,Q,focus).status===(bad?"counterexample":"certified"),"analytic point");ck(G.frontierPoint(F,Q,focus).status===(bad?"counterexample":"certified"),"specific analytic point");tested++;return}
    let c=C[a.length]+abs(p),V=[-R,R,0n,-c,c,1n-c,c-1n].filter(x=>abs(x)<=R);for(let x of [...new Set(V)])walk(a.concat(x))
   }walk([]);
   checkRows.push({p,safe_boxes:b.safe.length,unsafe_witness_boxes:b.unsafe.length,expected_safe_volume:expected,tested});
  }
  rows.push({N,R,focus,C,history:tr.length,specific:{nodes:F.stats.nodes,records:F.records.length},universal:{nodes:U.stats.nodes,records:U.records.length},checks:checkRows})
 }
 return G.serialize({scope:"constructed central unsafe box, changing nuisance prices, exact integer safe volume and boundary samples",rows})
};
