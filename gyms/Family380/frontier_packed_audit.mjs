// Direct packed lookup exact audit.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
import {packedFrontier380} from './frontier_packed.mjs';
const packedAudit380=function packedAudit380(G,S,C,K,P){
 const ck=(v,m)=>{if(!v)throw Error(m)},same=K.same;
 const counts={receipts:0,point:0,transport:0,forced_bigint:0,status_only:0,explicit:0,stale:0,unknown:0,prefix_reject:0,scaled_prefix:0,malformed:0,number_calls:0,bigint_calls:0,materializations:0,lookup_ints:0,open_ints:0,lookup_bytes:0,open_bytes:0};
 let seed=38020;const rnd=m=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%m};
 function charge(v){for(let k of ["number_calls","bigint_calls","materializations","lookup_ints","open_ints","lookup_bytes","open_bytes"])counts[k]+=v.stats[k]}
 function checkLookup(v,f,q,F,tr=null){
  const a=tr===null?G.frontierPoint(f,q,F):G.frontierTransport(f,tr,q,F),b=v.lookup(q,F);
  ck(same(a,b),"full reference parity");counts[tr===null?"point":"transport"]++;
  let c=v.lookup(q,F,{witness:false});let {witness,...expected}=a;ck(same(expected,c),"status-only parity");counts.status_only++;
  counts.stale+=a.stale??0;if(a.status==="unknown")counts.unknown++;
  return a
 }
 const base=C(G,S);
 for(let i=0;i<16;i++){
  let root=base.makeRoot(38021100+i),H=S.hs(root.N,root.R);
  for(let e of root.epochs)for(let F0 of [null,[],[0]]){
   let f=G.anchorFrontier(root.N,root.R,e.history,{focus:F0,nodeCap:3000}),p=K.encode(f).payload;
   counts.receipts++;const full=P.open(p),transport=P.open(p,root.epochs.at(-1).history),big=P.open(p,root.epochs.at(-1).history,{numberPath:false});
   for(let j=0;j<12;j++){
    let F=F0??Array.from({length:root.N},(_,i)=>i).filter(()=>rnd(2)),q={numerators:Array.from({length:root.N},()=>BigInt(rnd(17)-8)),denominator:BigInt(1+rnd(5))};
    checkLookup(full,f,q,F);let z=checkLookup(transport,f,q,F,root.epochs.at(-1).history);
    ck(same(big.lookup(q,F),z),"forced BigInt parity");counts.forced_bigint++;
    const rem=H.filter(h=>root.epochs.at(-1).history.every(t=>S.compatible(h,t,t.label))),bad=rem.some(h=>{let top=0n,d=h.map((a,k)=>a===null?null:q.denominator*a-BigInt(k&1?1:-1)*q.numerators[k>>1]);for(let k=0;k<d.length;k++)if(d[k]!==null&&F.includes(k>>1)&&d[k]>top)top=d[k];return d.some((x,k)=>x!==null&&!F.includes(k>>1)&&x>top)});
    if(z.status!=="unknown"){ck((z.status==="counterexample")===bad,"explicit transport");counts.explicit++}
   }
   const scaled=e.history.map(q=>({...q,numerators:q.numerators.map(x=>x*3n),denominator:q.denominator*3n}));P.open(p,scaled);counts.scaled_prefix++;
   let bad=e.history.map(q=>({...q,label:q.label.slice()}));bad[0].label[0]*=-1;let reject=false;try{P.open(p,bad)}catch(e){reject=String(e).includes("prefix label mismatch")}ck(reject,"changed prefix accepted");counts.prefix_reject++;
   for(let v of [full,transport,big])charge(v)
  }
 }
 // Unknown receipts and absent anchor/canonical/truncated inputs.
 let f=G.anchorFrontier(3,1n,[{price2:[0n,0n,0n],label:[1,1,1]}],{nodeCap:1}),p=K.encode(f).payload,v=P.open(p);
 ck(f.status==="unknown","fixture unknown");checkLookup(v,f,{price2:[0n,0n,0n]},[0]);charge(v);
 for(let i=0;i<p.length;i++){let bad=p.slice(0,i),reject=false;try{P.open(bad)}catch(e){reject=String(e).startsWith("Error: packed:")}ck(reject,"truncation accepted");counts.malformed++}
 let mal=[p.slice(),p.slice(),new Uint8Array(p.length+1)];mal[0][0]=0;mal[1][3]=3;mal[2].set(p);
 for(let b of mal){let reject=false;try{P.open(b)}catch(e){reject=String(e).startsWith("Error: packed:")}ck(reject,"malformed accepted");counts.malformed++}
 // Multi-byte masks and numeric boundary, including R=0, safe max
 // signed price, a multiplication forcing BigInt, and 333-bit R.
 const wide=[];
 for(let [N,R] of [[9,0n],[65,1n],[3,2n**51n],[3,2n**52n],[3,10n**100n]]){
  let f={status:"complete",N,R,focus:null,history:[],records:Array.from({length:2*N},(_,slot)=>({slot,demand:R,relative:Array.from({length:2*N},(_,j)=>j).filter(j=>(j>>1)!==(slot>>1)).map(j=>[j,null]),witness:Array.from({length:2*N},(_,j)=>j===slot?R:null)}))};
  let p=K.encode(f).payload,v=P.open(p),b=P.open(p,null,{numberPath:false});
  for(let D of [1n,2n,3n,10n**30n])for(let F of [[],[N-1],Array.from({length:N},(_,i)=>i)]){
   let q={numerators:Array.from({length:N},(_,i)=>i%2?-R:R),denominator:D},z=checkLookup(v,f,q,F);ck(same(z,b.lookup(q,F)),"wide numeric parity");counts.forced_bigint++
  }
  // explicit boundary price 2^53-1 and next integer force exact fallback.
  for(let x of [2n**53n-1n,2n**53n]){let q={numerators:Array(N).fill(x),denominator:1n},z=checkLookup(v,f,q,[]);ck(same(z,b.lookup(q,[])),"boundary parity");counts.forced_bigint++}
  wide.push({N,R:String(R),bytes:p.length,number_calls:v.stats.number_calls,bigint_calls:v.stats.bigint_calls});charge(v);charge(b)
 }
 return {scope:"fresh public packed parity audit, exact same-record reference and small explicit oracle",counts,wide}
};
console.log(JSON.stringify(packedAudit380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380(),packedFrontier380()),null,2));
