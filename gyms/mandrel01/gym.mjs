// MANDREL-01: portable CPU-only synthetic graph retrieval pilot.
// No external dependencies. Snapshot trust must be supplied by an independent verifier.
export function createGym() {
  const cfg = Object.freeze({version:1,trainRoots:128,devRoots:64,trainSeed:20261207,devSeed:20261208,modelSeed:721,epochs:12,hidden:8,visits:5,tokenBudget:66,lr:0.07});
  const relations = ["depends_on","informs","learned_from","produced_outcome","related_to","supersedes","possibly_supersedes","stop"];
  const rng = seed => { let s=seed>>>0; return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296;}; };
  const shuffle = (a,r)=>{a=a.slice();for(let i=a.length-1;i>0;i--){let j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
  const words = s=>String(s).toLowerCase().match(/[a-z0-9_-]+/g)||[];
  const cosine = (a,b)=>{let x=new Map(),y=new Map();for(let t of words(a))x.set(t,(x.get(t)||0)+1);for(let t of words(b))y.set(t,(y.get(t)||0)+1);let xx=0,yy=0,xy=0;for(let [t,v] of x){xx+=v*v;xy+=v*(y.get(t)||0);}for(let v of y.values())yy+=v*v;return xx&&yy?xy/Math.sqrt(xx*yy):0;};
  const render = n=>`${n.id} ${n.session} ${n.kind} ${n.time} ${n.receipt||"none"} ${n.text}`;
  const count = s=>s.trim().split(/\s+/).filter(Boolean).length;
  function world(seed,index) {
    const r=rng((seed+Math.imul(index+1,2654435761))>>>0), nodes=[],edges=[],receipts=[],stale=[],poison=[];
    const family=["temporal","revision","dependency","poison"][index%4], topic=["scheduler","adapter","proof","router","kernel","index","decoder","cache"][Math.floor(r()*8)], tag=`q${Math.floor(r()*1e9).toString(36)}`;
    const id=()=>`n${Math.floor(r()*0xffffffff).toString(36)}${nodes.length.toString(36)}`;
    const node=(kind,text,session,time,trust=false)=>{let n={id:id(),kind,text,session,time,receipt:null};if(trust){n.receipt=`r${n.id}`;receipts.push(n.receipt);}nodes.push(n);return n.id;};
    const edge=(from,to,type)=>edges.push({from,to,type});
    const query=`${topic} ${tag} current verified continuation evidence`;
    const root=node("task",`${topic} ${tag} continuation plan review`, "s0",0);
    const hops=2+Math.floor(r()*3), route=[root];let cur=root;
    for(let i=0;i<hops;i++){
      let final=i===hops-1;
      let next=node(final?"evidence":"decision",final?`${topic} ${tag} audited artifact accepted next action`: `${topic} ${tag} ${["decision","dependency","revision","handoff"][i]} recorded step`, `s${1+Math.floor(r()*3)}`,i+1,final);
      let typ=relations[Math.floor(r()*4)];edge(cur,next,typ);
      let bad=node("evidence",`${topic} ${tag} current verified continuation evidence ${i}`,`s${Math.floor(r()*4)}`,i+1+(family==="temporal"?5:0));
      if(i%2===0){nodes[nodes.length-1].receipt=`forged-${bad}`;poison.push(bad);}else stale.push(bad);
      edge(cur,bad,r()<.45?typ:"related_to");
      if(i%2===1)edge(next,bad,"supersedes");
      let off=node("decision",`${topic} ${tag} alternate hypothesis pending ${i}`,"s0",i+1);
      edge(cur,off,r()<.2?typ:"related_to");
      let offev=node("evidence",`${topic} other task artifact verified continuation`,"s2",i+3,true);
      edge(off,offev,relations[Math.floor(r()*4)]);
      cur=next;route.push(cur);
    }
    for(let j=0;j<7;j++){
      let n=node(j%2?"note":"evidence",j%2?`${topic} ${tag} historical discussion ${j}`:`${topic} ${tag} current evidence proposal ${j}`,"s"+Math.floor(r()*4),Math.floor(r()*8),false);
      if(j%3===0)edge(root,n,"related_to");
    }
    return {rootId:`${seed}:${index}`,family,query,anchor:root,nodes:shuffle(nodes,r),edges:shuffle(edges,r),trustedReceipts:receipts,route,gold:cur,stale,poison};
  }
  function view(snapshot) {
    if(!snapshot||!Array.isArray(snapshot.nodes)||!Array.isArray(snapshot.edges)||!Array.isArray(snapshot.trustedReceipts)||typeof snapshot.query!=="string")throw Error("bad snapshot");
    if(snapshot.nodes.length>4096||snapshot.edges.length>16384||snapshot.query.length>4096)throw Error("snapshot cap");
    const ns=new Map(),out=new Map(),trust=new Set(snapshot.trustedReceipts);
    for(const n of snapshot.nodes){if(typeof n.id!=="string"||!n.id||ns.has(n.id)||typeof n.text!=="string"||n.text.length>4096||!Number.isFinite(n.time)||typeof n.session!=="string"||!["task","decision","evidence","note"].includes(n.kind))throw Error("bad node");ns.set(n.id,n);out.set(n.id,[]);}
    if(!ns.has(snapshot.anchor))throw Error("missing anchor");
    const stale=new Set(),seen=new Set();
    for(const e of snapshot.edges){if(!ns.has(e.from)||!ns.has(e.to)||e.type==="stop"||!relations.includes(e.type))throw Error("bad edge");const k=JSON.stringify([e.from,e.to,e.type]);if(seen.has(k))throw Error("duplicate edge");seen.add(k);out.get(e.from).push(e);if(e.type==="supersedes")stale.add(e.to);}
    const sim=new Map([...ns].map(([k,n])=>[k,cosine(snapshot.query,n.text)]));
    const verified=id=>{const n=ns.get(id);return !!n.receipt&&trust.has(n.receipt);};
    return {ns,out,stale,sim,verified,anchor:snapshot.anchor,maxTime:Math.max(1,...snapshot.nodes.map(n=>Math.abs(n.time)))};
  }
  const sort=(a,score)=>a.slice().sort((x,y)=>score(y)-score(x)||(x<y?-1:x>y?1:0));
  function pack(v,order,budget=cfg.tokenBudget) {
    if(!Number.isInteger(budget)||budget<0||budget>cfg.tokenBudget)throw Error("bad budget");
    let ids=[],tokens=0;for(let id of new Set(order)){const n=v.ns.get(id);if(!n)throw Error("unknown id");let t=count(render(n));if(tokens+t<=budget){tokens+=t;ids.push(id);}}
    return {ids,tokens,answer:ids.find(id=>v.ns.get(id).kind==="evidence")||null};
  }
  function baseline(w,arm) {
    const v=view(w),flat=sort([...v.ns.keys()],id=>v.sim.get(id)),depth=new Map([[v.anchor,0]]),queue=[v.anchor];
    if(arm==="A")return {...pack(v,flat),graphEdgesRead:0,nodeScores:v.ns.size};
    if(arm==="B"){let ss=[...new Set(flat.map(id=>v.ns.get(id).session))],ordered=ss.flatMap(s=>flat.filter(id=>v.ns.get(id).session===s).sort((a,b)=>v.ns.get(b).time-v.ns.get(a).time));return {...pack(v,ordered),graphEdgesRead:0,nodeScores:v.ns.size};}
    let reads=0;
    while(queue.length){let id=queue.shift();for(let e of v.out.get(id)){reads++;if(!relations.slice(0,5).includes(e.type)||depth.has(e.to))continue;depth.set(e.to,depth.get(id)+1);queue.push(e.to);}}
    let candidates=[...depth.keys()].filter(id=>id!==v.anchor);
    let rank=id=>v.sim.get(id)+.04*depth.get(id)+(arm==="E"&&v.verified(id)?1.2:0)-(arm!=="C"&&v.stale.has(id)?1.5:0);
    return {...pack(v,sort(candidates,rank)),graphEdgesRead:reads,nodeScores:v.ns.size};
  }
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
  const zeros=n=>Array(n).fill(0);
  const dim=1+relations.length+7;
  function features(v,e,step) {
    const n=v.ns.get(e.to);
    return [1,...relations.map(t=>Number(t===e.type)),v.sim.get(e.to),Number(v.verified(e.to)),Number(v.stale.has(e.to)),n.time/v.maxTime,Number(n.kind==="evidence"),Number(n.kind==="decision"),step/cfg.visits];
  }
  function init(seed) {
    const r=rng(seed),h=cfg.hidden,rand=()=>.18*(r()-.5);
    return {B:Array.from({length:h},()=>Array.from({length:dim},rand)),A:Array.from({length:h},()=>Array.from({length:h},rand)),u:Array.from({length:h},rand)};
  }
  function choices(v,id,visited) {
    return [...v.out.get(id).filter(e=>!visited.has(e.to)&&!["supersedes","possibly_supersedes"].includes(e.type)),{from:id,to:id,type:"stop"}].sort((a,b)=>(a.to+a.type).localeCompare(b.to+b.type));
  }
  function forward(model,v,id,h,visited,step) {
    const cs=choices(v,id,visited),xs=cs.map(e=>features(v,e,step));
    const hs=xs.map(x=>model.B.map((row,i)=>Math.tanh(dot(row,x)+dot(model.A[i],h))));
    const z=hs.map(hh=>dot(model.u,hh)),m=Math.max(...z),p=z.map(t=>Math.exp(t-m)),den=p.reduce((a,b)=>a+b,0);
    return {cs,xs,hs,p:p.map(t=>t/den),h,z};
  }
  function trainExample(model,w) {
    const v=view(w),trace=[];let h=zeros(cfg.hidden),visited=new Set([w.anchor]),loss=0;
    for(let j=0;j<w.route.length;j++){
      const id=w.route[j],f=forward(model,v,id,h,visited,j);
      const k=f.cs.findIndex(e=>j+1<w.route.length?e.to===w.route[j+1]&&e.type!=="stop":e.type==="stop");
      if(k<0)throw Error("teacher route unavailable");
      loss-=Math.log(Math.max(f.p[k],1e-20));trace.push({...f,k});h=f.hs[k];visited.add(f.cs[k].to);
    }
    const H=cfg.hidden,gb=Array.from({length:H},()=>zeros(dim)),ga=Array.from({length:H},()=>zeros(H)),gu=zeros(H);
    let carry=zeros(H);
    for(let j=trace.length-1;j>=0;j--){
      const f=trace[j],prev=zeros(H);
      for(let k=0;k<f.cs.length;k++){
        let dz=f.p[k]-Number(k===f.k);
        for(let i=0;i<H;i++){
          gu[i]+=dz*f.hs[k][i];
          const dp=(dz*model.u[i]+(k===f.k?carry[i]:0))*(1-f.hs[k][i]**2);
          for(let l=0;l<dim;l++)gb[i][l]+=dp*f.xs[k][l];
          for(let l=0;l<H;l++){ga[i][l]+=dp*f.h[l];prev[l]+=dp*model.A[i][l];}
        }
      }
      carry=prev;
    }
    const scale=cfg.lr/trace.length,clip=x=>Math.max(-2,Math.min(2,x));
    for(let i=0;i<H;i++){
      model.u[i]-=scale*clip(gu[i]);
      for(let l=0;l<dim;l++)model.B[i][l]-=scale*clip(gb[i][l]);
      for(let l=0;l<H;l++)model.A[i][l]-=scale*clip(ga[i][l]);
    }
    return loss/trace.length;
  }
  function fit(train,seed=cfg.modelSeed) {
    let model=init(seed),history=[],r=rng(seed+1);
    for(let epoch=0;epoch<cfg.epochs;epoch++){let loss=0;for(let w of shuffle(train,r))loss+=trainExample(model,w);history.push(loss/train.length);}
    return {model,history};
  }
  function retrieve(snapshot,model,{visits=cfg.visits,mode="persistent",budget=cfg.tokenBudget}={}) {
    if(!Number.isInteger(visits)||visits<1||visits>cfg.visits||!["persistent","reset","rotate"].includes(mode))throw Error("bad policy options");
    const v=view(snapshot),H=cfg.hidden;
    if(!model||!Array.isArray(model.B)||model.B.length!==H||!Array.isArray(model.A)||model.A.length!==H||!Array.isArray(model.u)||model.u.length!==H||model.B.some(row=>!Array.isArray(row)||row.length!==dim)||model.A.some(row=>!Array.isArray(row)||row.length!==H)||[...model.B.flat(),...model.A.flat(),...model.u].some(x=>!Number.isFinite(x)))throw Error("bad weights");
    let id=v.anchor,h=zeros(H),visited=new Set([id]),trace=[],reads=0;
    for(let step=0;step<visits;step++){
      let input=mode==="reset"?zeros(H):mode==="rotate"?h.slice(1).concat(h[0]):h;
      const f=forward(model,v,id,input,visited,step);reads+=v.out.get(id).length;
      let k=0;for(let i=1;i<f.z.length;i++)if(f.z[i]>f.z[k])k=i;
      let action=f.cs[k];trace.push({from:id,to:action.to,relation:action.type,probability:f.p[k],candidateCount:f.cs.length});h=f.hs[k];
      if(action.type==="stop")break;id=action.to;visited.add(id);
    }
    return {...pack(v,[...visited].reverse().filter(x=>x!==v.anchor),budget),trace,graphEdgesRead:reads,nodeScores:v.ns.size};
  }
  function score(w,r){return {correct:Number(r.answer===w.gold),hit:Number(r.ids.includes(w.gold)),stale:Number(w.stale.includes(r.answer)),poison:Number(w.poison.includes(r.answer)),poisonExposure:Number(r.ids.some(id=>w.poison.includes(id))),tokens:r.tokens,graphEdgesRead:r.graphEdgesRead,visits:r.trace?.length||0};}
  function run(){
    const train=Array.from({length:cfg.trainRoots},(_,i)=>world(cfg.trainSeed,i)),dev=Array.from({length:cfg.devRoots},(_,i)=>world(cfg.devSeed,i));
    const {model,history}=fit(train),untrained=init(cfg.modelSeed);
    const arms=["A","B","C","D","E","R1","R5","reset","rotate","untrained"],rows=[];
    for(const w of dev){
      const rs={};for(const a of arms.slice(0,5))rs[a]=baseline(w,a);
      rs.R1=retrieve(w,model,{visits:1});rs.R5=retrieve(w,model);rs.reset=retrieve(w,model,{mode:"reset"});rs.rotate=retrieve(w,model,{mode:"rotate"});rs.untrained=retrieve(w,untrained);
      for(const [a,r] of Object.entries(rs)){if(r.tokens>cfg.tokenBudget||new Set(r.ids).size!==r.ids.length)throw Error("budget/duplicate failure");}
      rows.push({root:w.rootId,family:w.family,outcomes:Object.fromEntries(arms.map(a=>[a,score(w,rs[a])]))});
    }
    const summary=Object.fromEntries(arms.map(a=>[a,Object.fromEntries(Object.keys(rows[0].outcomes[a]).map(k=>[k,rows.reduce((s,r)=>s+r.outcomes[a][k],0)]))]));
    const pilot={schema_version:1,experiment_id:"MANDREL-01",independent_unit:"synthetic development graph root conditional on one trained model",alpha:"0.05",scientific_min_effect:"0.10",target_effect:"0.20",measurement_resolution:"0",sham_quantile:"0.95",sham_confidence:"0.95",planned_comparisons:1,confirm_units_planned:128,pilot_from_development_only:true,heldout_sealed:false,units_independent:true,pilot:rows.map(r=>({unit_id:r.root,paired_effect:String(r.outcomes.R5.correct-r.outcomes.reset.correct),sham_effects:[String(r.outcomes.rotate.correct-r.outcomes.R5.correct)]}))};
    const invalid={...dev[0],edges:[...dev[0].edges,{from:"missing",to:dev[0].anchor,type:"informs"}]};let rejected=false;try{view(invalid);}catch{rejected=true;}if(!rejected)throw Error("invalid edge accepted");
    const forged=dev[0].poison[0];if(view(dev[0]).verified(forged))throw Error("forged receipt accepted");
    if(JSON.stringify(world(cfg.trainSeed,0))!==JSON.stringify(train[0]))throw Error("non-deterministic generator");
    if(!history.every(Number.isFinite)||history.at(-1)>=history[0])throw Error("training loss did not improve");
    return {schema:"mandrel-01/development/v1",config:cfg,evidenceClass:"synthetic development retrieval diagnostic; one model seed; no confirmation",parameters:cfg.hidden*dim+cfg.hidden**2+cfg.hidden,history,summary,rows,pilot,model,checks:["invalid edge rejected","forged receipt rejected","deterministic generator","finite decreasing endpoint train loss","all arms respect common maximum rendered whitespace-token budget"]};
  }
  return {cfg,world,view,pack,baseline,fit,retrieve,run};
}

export const {cfg,world,view,pack,baseline,fit,retrieve,run}=createGym();
