// EVALSA v0.1 exact finite reference. Node >=20; no dependencies.
import {readFileSync} from 'node:fs';
function words(alphabet,d){let levels=[[""]];for(let i=1;i<=d;i++)levels.push(levels[i-1].flatMap(w=>alphabet.map(a=>w+a)));return levels.flat();}

function range(n){return Array.from({length:n},(_,i)=>i)}

function run(maps,w,x){for(const a of w)x=maps[a][x];return x}

function classes(signatures){const m=new Map();return signatures.map(s=>{const k=JSON.stringify(s);if(!m.has(k))m.set(k,m.size);return m.get(k)})}

function samePartition(a,b){return a.every((x,i)=>a.every((y,j)=>(x===y)===(b[i]===b[j])))}

function refine(maps,q,d){const alphabet=Object.keys(maps).sort();let c=classes(q);for(let i=0;i<d;i++)c=classes(q.map((y,x)=>[y,...alphabet.map(a=>c[maps[a][x]])]));return c}

function brute(maps,q,d){const ws=words(Object.keys(maps).sort(),d);return classes(q.map((_,x)=>ws.map(w=>q[run(maps,w,x)])))}

function classCount(c){return new Set(c).size}

function witness(maps,q,x,y,d){return words(Object.keys(maps).sort(),d).find(w=>q[run(maps,w,x)]!==q[run(maps,w,y)])??null}

function scheduleSignature(maps,q,w,d){const ws=words(Object.keys(maps).sort(),d);return JSON.stringify(q.map((_,x)=>ws.map(s=>q[run(maps,s,run(maps,w,x))])))}

function schedules(multiset){const out=[];function rec(prefix,counts){if(prefix.length===multiset.length){out.push(prefix);return}for(const a of Object.keys(counts).sort())if(counts[a]){counts[a]--;rec(prefix+a,counts);counts[a]++}}const counts={};for(const a of multiset)counts[a]=(counts[a]||0)+1;rec("",counts);return out}

function scheduleCount(maps,q,multiset,d){return new Set(schedules(multiset).map(w=>scheduleSignature(maps,q,w,d))).size}

function firstScheduleWitness(maps,q,u,v,d){for(const s of words(Object.keys(maps).sort(),d))for(const x of range(q.length)){const a=q[run(maps,u+s,x)],b=q[run(maps,v+s,x)];if(a!==b)return {suffix:s,state:x,left:a,right:b}}return null}

function conflicts(rows){return rows.map((r,i)=>rows.map((s,j)=>i!==j&&r.some((a,k)=>a!==null&&s[k]!==null&&a!==s[k])))}

function chromatic(g){const n=g.length;if(n===0)return 0;const order=range(n).sort((a,b)=>g[b].filter(Boolean).length-g[a].filter(Boolean).length||a-b);for(let k=1;k<=n;k++){const color=Array(n).fill(-1);function visit(t){if(t===n)return true;const i=order[t];for(let c=0;c<k;c++){if(g[i].some((edge,j)=>edge&&color[j]===c))continue;color[i]=c;if(visit(t+1))return true;color[i]=-1}return false}if(visit(0))return k}throw Error("coloring")}

function bitSize(n){if(n<1)throw Error("empty");let b=0;while(2**b<n)b++;return b}

function binaryRows(n,mode){return range(2**n).map(x=>{const bits=range(n).map(j=>(x>>j)&1);const sum=bits.reduce((a,b)=>a+b,0);if(mode==="all")return bits;if(mode==="parity")return [sum%2];if(mode==="weight")return [sum];if(mode==="first")return [bits[0]];if(mode==="adjacent_xor")return bits.slice(1).map((b,i)=>b^bits[i]);throw Error("mode")})}

function capacity(n,mode){const count=classCount(classes(binaryRows(n,mode)));return {classes:count,bits:bitSize(count)}}

function projected(maps,q,x,a,b,suffix){const left=run(maps,a+b,x),right=run(maps,b+a,x);return {left_state:left,right_state:right,current_gap:Math.abs(q[left]-q[right]),future_gap:Math.abs(q[run(maps,suffix,left)]-q[run(maps,suffix,right)]),first_witness:witness(maps,q,left,right,3)}}

function allMaps(n){return range(n**n).map(z=>range(n).map(i=>Math.floor(z/n**i)%n))}

function assert(cond,msg){if(!cond)throw Error(msg)}

function campaign(){let quotientChecks=0,stabilityChecks=0,extensionChecks=0;const counts=[0,0,0,0];const all=allMaps(3);for(const A of all)for(const B of all)for(let mask=0;mask<8;mask++){const maps={A,B},q=range(3).map(i=>(mask>>i)&1);for(let d=0;d<=3;d++){const r=refine(maps,q,d),b=brute(maps,q,d);assert(samePartition(r,b),"refinement vs words");quotientChecks++;if(d<3){const n=refine(maps,q,d+1);assert(n.every((x,i)=>n.every((y,j)=>x!==y||r[i]===r[j])),"monotonic");}if(d===3)assert(samePartition(r,refine(maps,q,4)),"finite stabilization");}stabilityChecks++;const r=refine(maps,q,2);counts[classCount(r)]++;for(const x of range(3))for(const y of range(3))if(r[x]===r[y])for(const a of ["A","B"]){const prev=refine(maps,q,1);assert(prev[maps[a][x]]===prev[maps[a][y]],"graded right extension");extensionChecks++}}
const capacities=[];for(let n=1;n<=8;n++)for(const mode of ["all","parity","weight","first","adjacent_xor"]){const r=capacity(n,mode);const expected=mode==="all"?2**n:mode==="weight"?n+1:mode==="adjacent_xor"?2**(n-1):2;assert(r.classes===expected,"capacity closed form");capacities.push({n,mode,...r})}
const partial=[[0,null],[null,0],[1,null]],triangle=[[0,null,0],[1,0,null],[null,1,1]];assert(chromatic(conflicts(partial))===2,"partial incompatibility");assert(chromatic(conflicts(triangle))===3,"triangle");
const maps={A:[1,0,3,2],B:[0,3,2,1],C:[0,2,1,3]},q=[0,1,0,1];const ws=schedules("AABBCC");const scheduleClasses=range(4).map(d=>scheduleCount(maps,q,"AABBCC",d));let scheduleExtensionChecks=0,orderChecks=0,hiddenNow=0,delayed=0;for(const u of ws)for(const v of ws)if(scheduleSignature(maps,q,u,2)===scheduleSignature(maps,q,v,2))for(const a of Object.keys(maps)){assert(scheduleSignature(maps,q,u+a,1)===scheduleSignature(maps,q,v+a,1),"schedule right congruence");scheduleExtensionChecks++}
for(const w of ws)for(let i=0;i<w.length-1;i++)if(w[i]!==w[i+1])for(const x of range(4)){const prefix=w.slice(0,i),suffix=w.slice(i+2),a=w[i],b=w[i+1];const h=run(maps,prefix,x),p=projected(maps,q,h,a,b,suffix);const v=prefix+b+a+suffix;assert(p.future_gap===Math.abs(q[run(maps,w,x)]-q[run(maps,v,x)]),"context projected exact");orderChecks++;if(p.current_gap===0){hiddenNow++;if(p.future_gap>0)delayed++}}
const example=projected(maps,q,0,"A","B","C");assert(example.current_gap===0&&example.future_gap===1&&example.first_witness==="C","delayed witness");
return {scope:"finite deterministic exact arithmetic, no neural training",systems:all.length**2*8,quotientChecks,stabilityChecks,extensionChecks,quotientClassHistogram:counts.slice(1),capacityCases:capacities.length,capacityN8:capacities.filter(x=>x.n===8),conflictExamples:{pathlessEdge:chromatic(conflicts(partial)),triangle:chromatic(conflicts(triangle))},scheduleWords:ws.length,scheduleClasses,scheduleExtensionChecks,orderChecks,hiddenNow,delayed,delayedWitness:example}}

function rng(seed){let x=seed>>>0;return n=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return (x>>>8)%n}}

function solve(task){const p=task.input;switch(task.family){case"capacity":return capacity(p.n,p.mode);case"conflict":{const k=chromatic(conflicts(p.rows));return {colors:k,bits:bitSize(k)}}case"quotient":return {partition:refine(p.maps,p.q,p.depth),classes:classCount(refine(p.maps,p.q,p.depth)),witness:witness(p.maps,p.q,p.pair[0],p.pair[1],p.depth)};case"schedule":return {classes:scheduleCount(p.maps,p.q,p.multiset,p.depth),witness:firstScheduleWitness(p.maps,p.q,p.u,p.v,p.depth)};case"commutator":return projected(p.maps,p.q,p.x,p.a,p.b,p.suffix);default:throw Error("family")}}

function makeGym(){let tasks=[];for(const [split,ns,sz,seed] of [["train",[2,3],3,701],["dev",[4],4,1701],["test",[5,6],5,2701]]){const next=rng(seed);const add=(family,input)=>{const root=split+"-"+family+"-"+tasks.filter(t=>t.split===split&&t.family===family).length;tasks.push({id:root,split,family,input})};for(const n of ns)for(const mode of ["all","parity","weight","first","adjacent_xor"])add("capacity",{n,mode});for(let t=0;t<12;t++){const rows=range(sz+1).map(()=>range(sz).map(()=>{const v=next(3);return v===2?null:v}));add("conflict",{rows});const maps={A:range(sz).map(()=>next(sz)),B:range(sz).map(()=>next(sz)),C:range(sz).map(()=>next(sz))},q=range(sz).map(()=>next(2));const depth=1+next(3),x=next(sz),y=(x+1+next(sz-1))%sz;add("quotient",{maps,q,depth,pair:[x,y]});const sw=schedules("AABBCC");const u=sw[next(sw.length)],v=sw[(sw.indexOf(u)+1+next(sw.length-1))%sw.length];add("schedule",{maps,q,multiset:"AABBCC",depth:next(3),u,v});add("commutator",{maps,q,x,a:"A",b:"B",suffix:words(["A","B","C"],3)[next(40)]})}}const keys=tasks.map(t=>({id:t.id,answer:solve(t)}));assert(new Set(tasks.map(t=>t.id)).size===tasks.length,"unique ids");for(const t of tasks.filter(t=>t.family==="quotient"))assert(samePartition(refine(t.input.maps,t.input.q,t.input.depth),brute(t.input.maps,t.input.q,t.input.depth)),"gym quotient");return {tasks,keys}}

function stable(v){if(Array.isArray(v))return v.map(stable);if(v&&typeof v==="object")return Object.fromEntries(Object.keys(v).sort().map(k=>[k,stable(v[k])]));return v}

function score(task,response){const exact=JSON.stringify(stable(solve(task)))===JSON.stringify(stable(response?.answer));return {exact,explanation_present:typeof response?.explanation==="string"&&response.explanation.trim().length>0}}

export {campaign,makeGym,solve,score,refine,brute,witness,scheduleSignature,projected};
const args=process.argv.slice(2);
if(args.includes('--check')) { const r=campaign(),g=makeGym(); const saved=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8')); assert(JSON.stringify(stable(r))===JSON.stringify(stable(saved)),'receipt mismatch'); const rows=JSON.parse(readFileSync(new URL('./gym/tasks.json',import.meta.url),'utf8')); const keys=JSON.parse(readFileSync(new URL('./gym/answer_key.json',import.meta.url),'utf8')); assert(JSON.stringify(stable(g.tasks))===JSON.stringify(stable(rows)),'task mismatch'); assert(JSON.stringify(stable(g.keys))===JSON.stringify(stable(keys)),'key mismatch'); for(const t of rows){const k=keys.find(x=>x.id===t.id);assert(score(t,{answer:k.answer,explanation:'self-check'}).exact,'score');assert(!score(t,{answer:null}).exact,'negative score');} console.log(JSON.stringify(r,null,2)); }
else if(args[0]==='--score') {const g=makeGym(), input=JSON.parse(readFileSync(args[1],'utf8')); const ids=new Set(); const out=input.map(r=>{assert(!ids.has(r.id),'duplicate response');ids.add(r.id);const t=g.tasks.find(t=>t.id===r.id);assert(t,'unknown task');return {id:r.id,split:t.split,family:t.family,...score(t,r)}});console.log(JSON.stringify(out,null,2));}
