// Public two-coordinate training transcripts, deduplicated by observable prefix.
// Node >=18. Default summary; --jsonl emits verified query and certificate packets.
const publicExtremal = function publicExtremal(){
 const R=3,n=2,H=[],P=[];
 for(const h0 of [-1,1])for(const a0 of [1,2,3])for(const h1 of [-1,1])for(const a1 of [1,2,3])H.push({sign:[h0,h1],demand:[a0,a1]});
 for(let x=-R;x<=R;x++)for(let y=-R;y<=R;y++)P.push([x,y]);
 function allowed(h,p,z){const surplus=h.demand.map((a,i)=>a-h.sign[i]*p[i]),m=Math.max(...surplus);return m<0||surplus.every((v,i)=>v!==m||z[i]===h.sign[i])}
 const labels=[[-1,-1],[-1,1],[1,-1],[1,1]];
 const compat=P.map(p=>labels.map(z=>H.map(h=>allowed(h,p,z))));
 const countWorst=(m,i)=>Math.max(...compat[i].map(q=>m.filter(j=>q[j]).length));
 const choose=m=>P.reduce((best,_,i)=>countWorst(m,i)<countWorst(m,best)?i:best,0);
 const signMeet=m=>m.every(j=>H[j].sign.every((s,k)=>s===H[m[0]].sign[k]))?H[m[0]].sign.map(s=>s*R):null;
 const packets=new Map();
 function add(kind,trace,m,answer,explanation){let key=kind+JSON.stringify(trace);if(packets.has(key))return;packets.set(key,{schema:"family380.public.v1",split:"public_training",family:"EXTREMAL-01",world_id:"two-coordinate-public-transcript-"+packets.size,input:{coordinates:n,demand_range:[1,R],price_grid:[-R,R],oracle_rule:"every maximal nonnegative surplus label must be correct; other labels are arbitrary",trace,task:kind},answer,explanation,verification:"exact finite enumeration; all consistent hypotheses retained",source:"public two-coordinate reference, not protected evaluation roots"})}
 let maxQueries=0;
 for(let h=0;h<H.length;h++){let m=H.map((_,i)=>i),trace=[];
   for(let t=0;t<=16;t++){
    const x=signMeet(m);
    if(x){if(!m.every(j=>H[j].demand.every((a,k)=>H[j].sign[k]*x[k]>=a)))throw Error("invalid cert");add("Return a vector satisfying every consistent hypothesis.",trace,m,{certificate:x,surviving_hypotheses:m.length},"Every surviving hypothesis agrees on its coordinate signs; magnitude 3 satisfies every allowed positive demand. Directly check all surviving demands.");maxQueries=Math.max(maxQueries,t);break}
    if(t===16)throw Error("budget exhausted");
    const p=choose(m),worst=countWorst(m,p);if(worst>=m.length)throw Error("no minimax progress");
    if(P.some((_,i)=>countWorst(m,i)<worst))throw Error("not minimax");
    add("Choose a minimax next price from the stated integer grid.",trace,m,{price:P[p],surviving_hypotheses:m.length,worst_case_next_survivors:worst},"Filter the hypothesis family by every observed legal label. At each candidate price, enumerate all four possible replies and count their compatible survivors. Minimize the largest survivor count, using lexicographic ties.");
    const legal=labels.map((z,i)=>({i,z,left:m.filter(j=>compat[p][i][j])})).filter(q=>compat[p][q.i][h]).sort((a,b)=>b.left.length-a.left.length||a.i-b.i);
    const q=legal[0];m=q.left;if(!m.includes(h))throw Error("lost true hypothesis");trace=trace.concat([{price:P[p],label:q.z}])
   }
 }
 const rows=[...packets.values()];return {stats:{hidden_worlds:H.length,unique_transcript_packets:rows.length,query_decision_packets:rows.filter(x=>x.answer.price).length,terminal_certificate_packets:rows.filter(x=>x.answer.certificate).length,max_queries:maxQueries},rows};
};
const result=publicExtremal();
if(process.argv.includes('--jsonl')){for(const r of result.rows)console.log(JSON.stringify(r));}else{console.log(JSON.stringify(result.stats,null,2));}
