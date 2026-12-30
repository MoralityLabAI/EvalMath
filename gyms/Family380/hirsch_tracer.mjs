// Exact base tracer of the upstream Hirsch recursion, trivial signature.
// Node >=18; no dependencies. Unbounded system, not the full counterexample.
const tracer380 = function tracer380(){
 const check=(x,m)=>{if(!x)throw Error(m)};
 const results=[];
 for(const J of [1,2,3,4,8])for(const s of [1,2,4,8,16,32,64]){
  const m=J+1,d=m+1,rows=[];
  // x in [0,s+1], each z_i >= k*x - k(k+1)/2 for k=0..s.
  rows.push({x:-1,z:-1,c:0,b:0},{x:1,z:-1,c:0,b:s+1});
  for(let i=0;i<m;i++)for(let k=0;k<=s;k++)rows.push({x:k,z:i,c:-1,b:k*(k+1)/2});
  const vertices=Array.from({length:s+2},(_,x)=>({x,z:Array(m).fill(x*(x-1)/2)}));
  function active(v){const a=[];for(let i=0;i<rows.length;i++){const r=rows[i],lhs=r.x*v.x+(r.z<0?0:r.c*v.z[r.z]);check(lhs<=r.b,"feasibility");if(lhs===r.b)a.push(i)}return a}
  const tight=vertices.map(active);
  // Exact rank of active rows: a row with z_i has coefficient -1 on its own coordinate.
  // Rank is #distinct z coordinates plus 1 iff a pure x row or distinct slopes for one z_i.
  function rank(indices){let z=new Map(),pure=false;for(let i of indices){const r=rows[i];if(r.z<0)pure=true;else if(z.has(r.z)&&z.get(r.z)!==r.x)pure=true;else z.set(r.z,r.x)}return z.size+(pure?1:0)}
  // Every vertex has each z_i at its floor (otherwise two-sided free direction).
  // At any x other than a mark or endpoint, all active rows have one slope per
  // coordinate and no pure x row, so rank <= m < d. Thus the vertex list is complete.
  check(tight.every(t=>rank(t)===d),"vertex rank");
  const pairDims={},graph=vertices.map(()=>[]);
  for(let a=0;a<vertices.length;a++)for(let b=a+1;b<vertices.length;b++){const common=tight[a].filter(i=>tight[b].includes(i)),dim=d-rank(common);pairDims[dim]=(pairDims[dim]||0)+1;
   check(dim===(b===a+1?1:d),"common minimal face dimension");
   if(dim<=J){graph[a].push(b);graph[b].push(a)}
  }
  let dist=vertices.map(()=>-1),q=[0];dist[0]=0;for(let k=0;k<q.length;k++)for(const b of graph[q[k]])if(dist[b]<0){dist[b]=dist[q[k]]+1;q.push(b)}
  check(dist.at(-1)===s+1,"crossing graph distance");
  results.push({J,marks:s,dimension:d,rows:rows.length,vertices:vertices.length,endpoint_face_move_distance:dist.at(-1),pair_face_dimensions:pairDims,unbounded:true,simple:s===0||m===1});
 }
 return {scope:"exact base tracer from recursion.tex, trivial signature, finite vertex graph of unbounded blocking system; not bounded simple Hirsch family",cases:results};
};
console.log(JSON.stringify(tracer380(),null,2));
