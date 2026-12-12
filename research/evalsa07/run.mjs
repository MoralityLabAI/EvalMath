// EVALSA-07 finite graph and schedule support reference. Node >=20.
import {readFileSync} from 'node:fs';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function check(p,m){if(!p)throw Error(m)}

function pop(x){let c=0;for(;x;x&=x-1)c++;return c}

function parity(x){return pop(x)%2}

function full(n){return (1<<n)-1}

function rank(rows,m){const piv=Array(m).fill(0);let r=0;for(let x of rows)for(let k=m-1;k>=0;k--)if(x&(1<<k)){if(piv[k])x^=piv[k];else{piv[k]=x;r++;break}}return r}

function components(n,E,S=full(E.length)){const p=seq(n);function find(x){while(p[x]!==x)x=p[x];return x}for(let i=0;i<E.length;i++)if(S&(1<<i)){const [a,b]=E[i],u=find(a),v=find(b);p[u]=v}return new Set(seq(n).map(find)).size}

function adjacency(n,E){const a=seq(n).map(()=>[]);for(const [u,v] of E){a[u].push(v);a[v].push(u)}return a}

function bfs(n,E,r){const A=adjacency(n,E),d=Array(n).fill(Infinity),p=Array(n).fill(-1),q=[r];d[r]=0;for(let i=0;i<q.length;i++)for(const v of A[q[i]])if(d[v]===Infinity){d[v]=d[q[i]]+1;p[v]=q[i];q.push(v)}return {d,p}}

function cycleBasis(n,E){const parent=seq(n),tree=[],rest=[];function find(x){while(parent[x]!==x)x=parent[x];return x}E.forEach(([u,v],i)=>{const a=find(u),b=find(v);if(a!==b){parent[a]=b;tree.push(i)}else rest.push(i)});const A=seq(n).map(()=>[]);for(const i of tree){const [u,v]=E[i];A[u].push([v,i]);A[v].push([u,i])}return rest.map(i=>{const [u,v]=E[i],q=[[u,0]],seen=new Set([u]);for(let k=0;k<q.length;k++){const [x,s]=q[k];if(x===v)return s|(1<<i);for(const [y,j] of A[x])if(!seen.has(y)){seen.add(y);q.push([y,s|(1<<j)])}}throw Error("tree path")})}

function syndrome(H,x){return H.reduce((s,h,i)=>s|(parity(h&x)<<i),0)}

function visibleRank(H,m,S){return H.length-rank(H.map(h=>h&~S),m)}

function graphSweep(){let graphs=0,subsets=0,assignmentChecks=0,distributionCases=0,maxRank=0;for(let n=3;n<=5;n++){const all=[];for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)all.push([i,j]);for(let M=1;M<=full(all.length);M++){const E=all.filter((_,i)=>M&(1<<i));if(components(n,E)!==1)continue;const m=E.length,H=cycleBasis(n,E),r=H.length;check(r===m-n+1&&rank(H,m)===r,"cycle basis");maxRank=Math.max(maxRank,r);graphs++;for(let S=0;S<=full(m);S++){const k=visibleRank(H,m,S);check(k===pop(S)-n+components(n,E,S),"visible cycle rank");subsets++;if(n<=4||(n===5&&m<=6)){const buckets=new Map();for(let x=0;x<=full(m);x++){const y=x&S,z=syndrome(H,x);if(!buckets.has(y))buckets.set(y,Array(1<<r).fill(0));buckets.get(y)[z]++;assignmentChecks++}let best=0,tvNum=0;const count0=1<<(m-r);for(const c of buckets.values()){const nonzero=c.filter(v=>v>0);check(nonzero.length===(1<<(r-k))&&nonzero.every(v=>v===nonzero[0]),"posterior coset");best+=Math.max(...c);if(r)tvNum+=Math.abs(c[0]*((1<<r)-1)-c.slice(1).reduce((a,b)=>a+b,0))}check(best*(1<<(r-k))===(1<<m),"syndrome Bayes accuracy");if(r)check(tvNum===2*((1<<m)-(1<<(m-k))),"balanced consistency TV");distributionCases++}}}}return {graphs,subsets,distributionCases,assignmentChecks,maxRank}}

function cycle(n){return seq(n).map(i=>[i,(i+1)%n])}

function incident(n,E){const s=Array(n).fill(0);E.forEach(([u,v],i)=>{s[u]|=1<<i;s[v]|=1<<i});return s}

function cone(n,E,C,w){const A=adjacency(n,C),I=incident(n,E);let h=Array(n).fill(0);for(const a of w){const union=h.reduce((x,y)=>x|y,0);h=h.map((v,i)=>{if(a==="I"||a==="B")v|=I[i];if(a==="L"||a==="B")for(const j of A[i])v|=h[j];if(a==="G")v|=union;return v})}return h}

function backward(n,E,C,w,root){const A=adjacency(n,C),I=incident(n,E);let active=new Set([root]),seen=0;for(let i=w.length-1;i>=0;i--){const a=w[i],old=[...active];if(a==="I"||a==="B")for(const v of old)seen|=I[v];if(a==="L"||a==="B")for(const v of old)for(const u of A[v])active.add(u);if(a==="G")active=new Set(seq(n))}return seen}

function reachable(n,E,C,r,d){const ds=bfs(n,C,r).d;return E.reduce((s,[u,v],i)=>Math.min(ds[u],ds[v])<d?s|(1<<i):s,0)}

function gather(n,E,C,r,d){const {p, d:dist}=bfs(n,C,r);const owned=Array(n).fill(0),children=seq(n).map(()=>[]);for(let v=0;v<n;v++)if(p[v]>=0)children[p[v]].push(v);for(let i=0;i<E.length;i++){const [a,b]=E[i];const owner=dist[a]<=dist[b]?a:b;owned[owner]|=1<<i}let h=Array(n).fill(0);for(let k=0;k<d;k++)h=owned.map((s,v)=>children[v].reduce((x,u)=>x^h[u],s));return h[r]}

function words(d){let level=[""],out=[""];for(let i=0;i<d;i++){level=level.flatMap(w=>["I","L","G","B"].map(a=>w+a));out.push(...level)}return out}

function depth(n,E,C,r,S=full(E.length)){const ds=bfs(n,C,r).d;return 1+Math.max(...E.filter((_,i)=>S&(1<<i)).map(([u,v])=>Math.min(ds[u],ds[v])))}

function shortcut(n,E){const used=new Set(E.map(([a,b])=>[Math.min(a,b),Math.max(a,b)].join(",")));return [...E,...seq(n).filter(i=>i>0&&!used.has("0,"+i)).map(i=>[0,i])]}

function coneSweep(){let staticChecks=0,routeChecks=0,scheduleChecks=0,rankChecks=0;const rows=[];for(let n=3;n<=16;n++){const E=cycle(n),H=cycleBasis(n,E);for(const [kind,C] of [["local",E],["hub",shortcut(n,E)]])for(let root=0;root<n;root++){const D=depth(n,E,C,root);if(kind==="local")check(D===Math.ceil(n/2),"cycle depth");for(let d=0;d<=D+1;d++){const S=reachable(n,E,C,root,d);check(S===cone(n,E,C,"B".repeat(d))[root],"distance cone");staticChecks++;check(S===gather(n,E,C,root,d),"tree routed parity support");routeChecks++;check(visibleRank(H,E.length,S)===(d>=D?1:0),"cycle threshold");rankChecks++}if(root===0)rows.push({n,kind,depth:D,communicationEdges:C.length})}}for(let n=3;n<=8;n++){const E=cycle(n);for(const w of words(5)){const h=cone(n,E,E,w);for(let r=0;r<n;r++){check(h[r]===backward(n,E,E,w,r),"forward/backward time cone");scheduleChecks++}}}const E=cycle(12),H=cycleBasis(12,E);const example=["B","BB","BBBBB","BBBBBB","IG","GI","IB","BG","GB"].map(w=>({word:w,visible:pop(cone(12,E,E,w)[0]),visibleRank:visibleRank(H,E.length,cone(12,E,E,w)[0])}));check(example.find(x=>x.word==="IG").visibleRank===1&&example.find(x=>x.word==="GI").visibleRank===0,"schedule order");return {staticChecks,routeChecks,scheduleChecks,rankChecks,rows,example}}

function spectralControl(){const E=[[0,1],[1,2],[2,0],[0,3],[3,4],[4,5],[5,6],[6,7],[7,8],[8,0]],short=7,long=full(10)^7;const a=depth(9,E,E,0,short),b=depth(9,E,E,0,long);check(a===2&&b===4,"same graph different target");return {sameGraph:{n:9,edges:E,root:0,shortDepth:a,longDepth:b},diffusion:[8,16,32,64].map(n=>{const lambda=Math.cos(Math.PI/n)**2;return {n,gatherDepth:Math.ceil(n/2),slowModeStepsToTenth:Math.ceil(Math.log(.1)/Math.log(lambda))}})}}

function gym(){const rows=[];for(const [split,sizes] of [["train",[4,5,6,7]],["dev",[8,9]],["test",[10,11,12]]])for(const n of sizes){const E=cycle(n),H=cycleBasis(n,E);for(const w of ["B","BB","BBB","IG","GI","IBG","GBB"]){const S=cone(n,E,E,w)[0];rows.push({id:split+"-"+n+"-"+w,split,input:{n,edges:E,root:0,word:w},answer:{visibleEdgeIndices:seq(n).filter(i=>S&(1<<i)),visibleCycleRank:visibleRank(H,n,S),parityIdentifiable:visibleRank(H,n,S)===1}})}}return rows}

export {cycleBasis,visibleRank,cone,backward,depth,gym};
if(process.argv.includes('--check')){const r={graphs:graphSweep(),cones:coneSweep(),spectral:spectralControl(),gymCounts:{train:28,dev:14,test:21}};const expected=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));check(JSON.stringify(r)===JSON.stringify(expected),'receipt mismatch');const tasks=gym();check(JSON.stringify(tasks.map(({answer,...t})=>t))===JSON.stringify(JSON.parse(readFileSync(new URL('./gym/tasks.json',import.meta.url),'utf8'))),'tasks');check(JSON.stringify(tasks.map(({id,answer})=>({id,answer})))===JSON.stringify(JSON.parse(readFileSync(new URL('./gym/answer_key.json',import.meta.url),'utf8'))),'keys');console.log(JSON.stringify(r,null,2));}
