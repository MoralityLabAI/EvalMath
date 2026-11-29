// Exact nonadaptive comparator; Node >= 18.
const nonadaptive = function nonadaptive(){
 const H=[],P=[],n=3,R=2;
 for(let i=0;i<64;i++){let t=i,s=[],a=[];for(let j=0;j<n;j++){let x=t%4;t=Math.floor(t/4);s.push(x<2?-1:1);a.push(x%2+1)}H.push({s,a})}
 for(let x=-R;x<=R;x++)for(let y=-R;y<=R;y++)for(let z=-R;z<=R;z++)P.push([x,y,z]);
 const mask=(h,p)=>{const q=h.a.map((a,i)=>a-h.s[i]*p[i]),m=Math.max(...q);let a=0;for(let z=0;z<8;z++)if(m<0||q.every((v,i)=>v!==m||((z>>i)&1?1:-1)===h.s[i]))a|=1<<z;return a};
 const labels=P.map(p=>H.map(h=>mask(h,p))),pairs=[];
 for(let i=0;i<64;i++)for(let j=i+1;j<64;j++)if(H[i].s.some((s,k)=>s!==H[j].s[k]))pairs.push([i,j]);
 const cover=labels.map(L=>pairs.reduce((v,[i,j],k)=>(L[i]&L[j])===0?v|(1n<<BigInt(k)):v,0n));
 const count=m=>{let n=0;while(m){m&=m-1n;n++}return n};
 let remaining=(1n<<BigInt(pairs.length))-1n,schedule=[],coverage=[];
 while(remaining){let best=-1,score=0;for(let j=0;j<P.length;j++){let c=count(remaining&cover[j]);if(c>score){score=c;best=j}}if(best<0)throw Error("incomplete pair separation");schedule.push(best);remaining&=~cover[best];coverage.push({price:P[best],new_pairs:score,remaining:count(remaining)})}
 const masks=labels.map(L=>Array.from({length:8},(_,z)=>L.reduce((m,a,i)=>a&(1<<z)?m|(1n<<BigInt(i)):m,0n)));
 const solved=m=>{let sign=null;for(let i=0;i<64;i++)if(m&(1n<<BigInt(i))){if(sign===null)sign=H[i].s;else if(sign.some((s,j)=>s!==H[i].s[j]))return false}return true};
 const memo=new Map();function worst(m,t){if(solved(m))return 0;if(t===schedule.length)throw Error("unresolved transcript");let key=m.toString()+":"+t;if(memo.has(key))return memo.get(key);let w=0;for(const q of masks[schedule[t]])if(m&q)w=Math.max(w,1+worst(m&q,t+1));memo.set(key,w);return w}
 const bound=worst((1n<<64n)-1n,0);
 return {incompatible_pairs:pairs.length,static_queries:schedule.length,worst_all_legal_answers:bound,coverage,notes:"Greedy set cover over all pairs of opposite-sign hypotheses; exact separation of all incompatible pairs, not optimality of the schedule."};
};
console.log(JSON.stringify(nonadaptive(),null,2));
