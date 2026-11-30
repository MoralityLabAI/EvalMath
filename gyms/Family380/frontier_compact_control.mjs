// EXTREMAL-19 compact receipt policy campaign. Node >=18.
import {fastEnvelope380} from './envelope_graph.mjs';
import {sliceBisection380} from './slice_bisection.mjs';
import {frontierControl380} from './frontier_control.mjs';
import {witnessCodec380} from './frontier_codec.mjs';
const compactControl380=function compactControl380(G,S,C,K,P=null,Repair=null,Prepared=null){
 const ck=(v,m)=>{if(!v)throw Error(m)},A=["P","T","U","S"],caps=[128,256,512,1024],formats=["json","binary"],base=C(G,S);
 const ser=K.serial,receipt=K.receipt,scopeKey=F=>F.join(","),matches=(f,F)=>f.focus===null||scopeKey(f.focus)===scopeKey(F);
 function modal(batch){let m=new Map();for(let r of batch){let k=scopeKey(r.F);if(!m.has(k))m.set(k,{F:r.F,n:0});m.get(k).n++}return [...m.values()].sort((a,b)=>b.n-a.n||scopeKey(a.F).localeCompare(scopeKey(b.F)))[0].F}
 function jsonDecode(s){
  let f=JSON.parse(s);f.R=BigInt(f.R);
  f.history=f.history.map(q=>({numerators:q.numerators.map(BigInt),denominator:BigInt(q.denominator),label:q.label}));
  f.records=f.records.map(r=>({slot:r.slot,demand:BigInt(r.demand),relative:r.relative.map(([i,v])=>[i,v===null?null:BigInt(v)]),witness:r.witness.map(v=>v===null?null:BigInt(v))}));
  return f
 }
 const init=()=>({payload:null,lastFallback:0});
 const stateKey=(i,s)=>ser([i,s.payload===null?null:typeof s.payload==="string"?s.payload:Array.from(s.payload),s.lastFallback]);
 const payloadSize=s=>s.payload?.length??0;
 const sum=(x,k)=>x.reduce((s,r)=>s+(r[k]??0),0);
 function execute(root,epoch,state,a,format,cap,{audit=null,live=false,precheck=false,packed=false,numberPath=true,packedRepair=false,indexed=false,memoSuffix=false,prepared=false,preparedMemo=false}={}){
  const {N,R}=root,{history,batch}=epoch,scope=modal(batch);let payload=state.payload,cache=null,priorDecode=null,view=null;
  ck(!packed||format==="binary"&&P!==null,"packed mode requires binary codec and reader");
  ck(!packedRepair||packed&&Repair!==null&&!precheck,"packed repair requires packed lookup/repair and no legacy precheck");
  ck(!indexed||packed,"indexed mode requires packed lookup");ck(!memoSuffix||indexed,"suffix memo requires indexed mode");ck(!prepared||!packed&&Prepared!==null,"prepared expanded mode");ck(!preparedMemo||prepared,"prepared memo requires prepared view");
  let w={work:0,nodes:0,relaxations:0,propagation_checks:0,anchor_relaxations:0,comparison_checks:0,suffix_checks:0,prefix_checks:0,lookup_checks:0,serialization_units:0,cache_bytes:0,peak_candidate_bytes:0,builds:0,repairs:0,build_failures:0,over_cap:0,incomplete:0,evictions:0,cache_uses:0,unknowns:0,fallbacks:0,point_calls:0,correct:0,requests:batch.length,encoded_bytes:0,decoded_bytes:0,measured_ints:0,written_ints:0,read_ints:0,copied_bytes:0,history_hits:0,record_hits:0,validated_records:0,validated_history:0,decoded_records:0,decoded_history:0,avoided_encode_bytes:0,precheck_calls:0,precheck_label_tests:0,precheck_vetoes:0,precheck_lower_bytes:0,packed_open_bytes:0,packed_open_ints:0,packed_indexed_records:0,packed_prefix_checks:0,packed_lookup_calls:0,packed_lookup_bytes:0,packed_lookup_ints:0,packed_focus_slot_tests:0,packed_suffix_slot_tests:0,packed_materializations:0,packed_number_calls:0,packed_bigint_calls:0,packed_number_suffix_scans:0,packed_bigint_suffix_scans:0,packed_indexed_slots:0,packed_index_bytes:0,packed_index_bigint_values:0,packed_index_slot_reads:0,packed_suffix_memo_hits:0,packed_suffix_memo_misses:0,packed_actual_suffix_checks:0,prepared_prefix_checks:0,prepared_prepared_suffix_rows:0,prepared_lookup_calls:0,prepared_focus_slot_tests:0,prepared_actual_suffix_checks:0,prepared_suffix_slot_tests:0,prepared_suffix_memo_hits:0,prepared_suffix_memo_misses:0,prepared_witness_returns:0,repair_expansions:0,repair_open_bytes:0,repair_open_ints:0,repair_prefix_checks:0,repair_materializations:0,repair_read_bytes:0,repair_read_ints:0,repair_suffix_slot_tests:0,repair_clean_anchors:0,repair_dirty_anchors:0,repair_clean_records:0,repair_stale_records:0,repair_seed_validation_checks:0,repair_cold_scope:0};
  function charge(s){for(let k of ["nodes","relaxations","propagation_checks","anchor_relaxations","comparison_checks","suffix_checks"])w[k]+=s[k]??0}
  function point(r,fallback=false){
   if(fallback)w.fallbacks++;w.point_calls++;
   if(live){const p=G.dominance(N,R,history,r.q,r.F,{nodeCap:3000});ck(p.status===r.truth,"live fallback parity");charge(p.stats);return p.status}
   charge(r.point);return r.truth
  }
  function read(p){
   if(format==="json"){w.decoded_bytes+=p.length;let f=jsonDecode(p);w.decoded_records+=f.records.length;w.decoded_history+=f.history.length;return f}
   priorDecode=K.decode(p);for(let k of ["read_ints","decoded_records","decoded_history"])w[k]+=priorDecode.stats[k];w.decoded_bytes+=priorDecode.stats.read_bytes;return priorDecode.frontier
  }
  if(a==="P"){if(payload!==null)w.evictions++;payload=null}
  else if(payload!==null&&(!packed||!packedRepair&&(a==="U"||a==="S"))){cache=read(payload);if(packed)w.repair_expansions++}
  if((a==="U"||a==="S")&&packedRepair){
   let focus=a==="U"?null:scope,old=payload;
   const r=Repair.repair(N,R,history,focus,old,{cap,nodeCap:3000,numberPath});
   if(r.sameScope){w.repairs++;w.prefix_checks+=r.priorHistoryLength*N}else w.builds++;
   charge(r.stats);
   for(let [k,v] of Object.entries(r.extra))w[k]+=v;
   for(let k of ["measured_ints","written_ints","copied_bytes","history_hits","record_hits","validated_records","validated_history"])w[k]+=r.codec[k]??0;
   w.encoded_bytes+=r.codec.written_bytes;w.avoided_encode_bytes+=r.length-r.codec.written_bytes;
   w.serialization_units+=Math.ceil(r.length/32);w.peak_candidate_bytes=r.length;
   if(r.admitted){if(old!==null&&!r.sameScope)w.evictions++;payload=r.payload}
   else{w.build_failures++;if(r.status!=="complete")w.incomplete++;else w.over_cap++}
   // Optional audit expands only outside the normal packed execution.
   if(audit&&r.admitted)audit(K.decode(r.payload).frontier,root,epoch);
  }else if(a==="U"||a==="S"){
   let focus=a==="U"?null:scope,prior=cache&&((focus===null&&cache.focus===null)||(focus!==null&&cache.focus!==null&&scopeKey(focus)===scopeKey(cache.focus)))?cache:null;
   let veto=false;
   if(precheck&&format==="binary"){
    const possible=new Set();
    function legal(h){for(let q of history){w.precheck_label_tests++;if(!S.compatible(h,q,q.label))return false}return true}
    for(let j=0;j<2*N;j++){let h=Array(2*N).fill(null);h[j]=-R;if(legal(h))possible.add(j)}
    if(cache)for(let r of cache.records)if(legal(r.witness))for(let j=0;j<2*N;j++)if(r.witness[j]!==null)possible.add(j);
    w.precheck_calls++;w.precheck_lower_bytes=K.minBytes(N,R,history,focus,[...possible]);
    veto=w.precheck_lower_bytes>cap;
   }
   if(veto){w.precheck_vetoes++}
   else{
   if(prior){w.repairs++;w.prefix_checks+=prior.history.length*N}else w.builds++;
   let f=G.anchorFrontier(N,R,history,{focus,prior,nodeCap:3000});charge(f.stats);
   if(audit)audit(f,root,epoch);
   let candidate=null,length;
   if(format==="json"){
    candidate=ser(receipt(f));length=candidate.length;w.encoded_bytes+=length;
   }else{
    let plan=K.plan(f,priorDecode),r=K.encode(f,{planned:plan,cap:f.status==="complete"?cap:0});
    length=r.length;candidate=r.payload;
    for(let k of ["measured_ints","written_ints","copied_bytes","history_hits","record_hits","validated_records","validated_history"])w[k]+=r.stats[k]??0;
    w.encoded_bytes+=r.stats.written_bytes;w.avoided_encode_bytes+=length-r.stats.written_bytes
   }
   w.serialization_units+=Math.ceil(length/32);w.peak_candidate_bytes=length;
   if(f.status==="complete"&&length<=cap){
    ck(candidate!==null,"admitted missing payload");
    if(cache&&cache!==prior)w.evictions++;
    payload=candidate;
    // Keep the newly built exact object only during this epoch. The next
    // epoch must decode the sole retained serialized payload.
    cache=receipt(f)
   }else{w.build_failures++;if(f.status!=="complete")w.incomplete++;else w.over_cap++}
   }
  }
  w.cache_bytes=payload?.length??0;ck(w.cache_bytes<=cap,"retained cap");
  if(packed&&payload!==null)view=P.open(payload,history,{numberPath,indexed,memoSuffix});
  if(prepared&&cache!==null)view=Prepared.prepare(cache,history,{memoSuffix:preparedMemo});
  for(let r of batch){
   let z;if(a!=="P"&&(view?view.matches(r.F):cache&&matches(cache,r.F))){
    w.cache_uses++;let n=view?view.historyLength:cache.history.length,same=n===history.length;
    // Preserve legacy logical accounting for matched comparisons; actual
    // once-per-open prefix work is separately reported by packed_prefix_checks.
    if(!same)w.prefix_checks+=n*N;
    let p=view?view.lookup(r.q,r.F,{witness:false}):same?G.frontierPoint(cache,r.q,r.F):G.frontierTransport(cache,history,r.q,r.F);
    w.lookup_checks+=p.checks;w.suffix_checks+=p.suffix_checks??0;
    if(p.status==="unknown"){w.unknowns++;z=point(r,true)}else z=p.status
   }else z=point(r,a!=="P");
   ck(z===r.truth,"wrong classification");w.correct++
  }
  if(view)for(let [k,v] of Object.entries(view.stats))w[(prepared?"prepared_":"packed_")+k]+=v;
  w.work=w.relaxations+w.propagation_checks+w.anchor_relaxations+2*N*(w.comparison_checks+w.suffix_checks+w.lookup_checks)+w.prefix_checks+w.serialization_units;
  return {next:{payload,lastFallback:w.fallbacks/batch.length},work:w}
 }
 function aggregate(rows){let a={};for(let w of rows)for(let [k,v] of Object.entries(w)){if(typeof v!=="number")continue;if(k==="cache_bytes"||k==="peak_candidate_bytes")a[k]=Math.max(a[k]??0,v);else a[k]=(a[k]??0)+v}return a}
 function teacher(root,format,cap,audit){
  let memo=new Map(),states=[],transitions=0,work=0;
  function visit(i,s){
   if(i===root.epochs.length)return {id:-1,value:0};
   let k=stateKey(i,s);if(memo.has(k))return memo.get(k);
   let row={id:states.length,i,s,edges:[]};states.push(row);memo.set(k,row);
   for(let a of A){let o=execute(root,root.epochs[i],s,a,format,cap,{audit});transitions++;work+=o.work.work;let next=visit(i+1,o.next);row.edges.push({a,cost:o.work.work,total:o.work.work+next.value,next:next.id})}
   row.best=row.edges.reduce((b,e,i)=>e.total<row.edges[b].total?i:b,0);row.value=row.edges[row.best].total;return row
  }
  const top=visit(0,init());let leaves=0,best=Infinity;
  function enumerate(id,c){if(id<0){leaves++;best=Math.min(best,c);return}for(let e of states[id].edges)enumerate(e.next,c+e.cost)}
  enumerate(top.id,0);ck(leaves===4**root.epochs.length&&best===top.value,"DP enumeration");
  return {top,states,transitions,work,leaves}
 }
 function policy(root,format,cap,arm,teacherGraph=null,{live=false,audit=null,precheck=false,packed=false,numberPath=true,packedRepair=false,indexed=false,memoSuffix=false,prepared=false,preparedMemo=false}={}){
  let state=init(),rows=[],actions={P:0,T:0,U:0,S:0},id=teacherGraph?.top.id??-1;
  for(let i=0;i<root.epochs.length;i++){
   let a;
   if(arm==="point")a="P";
   else if(arm==="transport")a=state.payload===null?"U":"T";
   else if(arm==="scoped")a="S";
   else if(arm==="universal")a="U";
   else if(arm==="cap_band")a=cap<=512?"P":cap<=1024?"S":state.payload===null?"U":"T";
   else if(arm==="DP"){let row=teacherGraph.states[id];ck(stateKey(i,state)===stateKey(i,row.s),"DP state");a=row.edges[row.best].a}
   else throw Error("unknown policy");
   let o=execute(root,root.epochs[i],state,a,format,cap,{live,audit,precheck,packed,numberPath,packedRepair,indexed,memoSuffix,prepared,preparedMemo});
   if(teacherGraph){let r=teacherGraph.states[id],e=r.edges.find(x=>x.a===a);ck(e.cost===o.work.work,"policy DP replay");id=e.next}
   state=o.next;rows.push(o.work);actions[a]++
  }
  let w=aggregate(rows);if(arm==="DP")ck(w.work===teacherGraph.top.value,"optimal path");
  return {seed:root.seed,kind:root.kind,format,cap,arm,...w,actions,regret:teacherGraph?w.work-teacherGraph.top.value:null,epochs:rows}
 }
 function codecAudit(){
  const seen=new Set(),stats={receipts:0,json_bytes:0,binary_bytes:0,max_json_bytes:0,max_binary_bytes:0,history_rows:0,witness_records:0,point_checks:0,transport_checks:0,canonical_checks:0,incremental_checks:0,lower_checks:0,malformed_rejects:0,wide:[]};
  function audit(f,root,epoch){
   const key=ser(receipt(f));if(seen.has(key))return;seen.add(key);
   let e=K.encode(f),d=K.decode(e.payload),re=K.encode(d.frontier);
   ck(K.same(receipt(f),d.frontier),"lossless receipt");
   ck(re.length===e.length&&re.payload.every((x,i)=>x===e.payload[i]),"canonical encoding");
   const incr=K.encode(d.frontier,{prior:d});
   ck(incr.length===e.length&&incr.payload.every((x,i)=>x===e.payload[i])&&incr.stats.history_hits===f.history.length&&incr.stats.record_hits===f.records.length,"incremental all-hit encoding");
   ck(K.minBytes(f.N,f.R,f.history,f.focus,f.records.map(r=>r.slot))<=e.length,"binary lower bound");
   stats.receipts++;stats.json_bytes+=key.length;stats.binary_bytes+=e.length;stats.max_json_bytes=Math.max(stats.max_json_bytes,key.length);stats.max_binary_bytes=Math.max(stats.max_binary_bytes,e.length);stats.history_rows+=f.history.length;stats.witness_records+=f.records.length;stats.canonical_checks++;stats.incremental_checks++;stats.lower_checks++;
   for(let r of epoch.batch)if(matches(f,r.F)){
    ck(ser(G.frontierPoint(f,r.q,r.F))===ser(G.frontierPoint(d.frontier,r.q,r.F)),"point decode parity");stats.point_checks++;
    const next=root.epochs[f.history.length];if(next){ck(ser(G.frontierTransport(f,next.history,r.q,r.F))===ser(G.frontierTransport(d.frontier,next.history,r.q,r.F)),"transport decode parity");stats.transport_checks++}
   }
  }
  function stress(){
   for(let R of [1n,10n**30n,10n**100n]){
    const N=3,tr=[{numerators:[R,-R,0n],denominator:3n,label:[1,-1,1]},{numerators:[-4n*R,2n*R,R],denominator:2n,label:[-1,1,1]}];
    for(let focus of [null,[],[0,2]]){
     let f=G.anchorFrontier(N,R,tr,{focus,nodeCap:3000}),p=K.encode(f),d=K.decode(p.payload);ck(K.same(receipt(f),d.frontier),"wide round trip");
     let reject=K.encode(f,{cap:p.length-1});ck(reject.status==="over_cap"&&reject.payload===null&&reject.length===p.length&&reject.stats.written_bytes===0,"exact over-cap");
     stats.wide.push({R:String(R),focus,status:f.status,records:f.records.length,json_bytes:ser(receipt(f)).length,binary_bytes:p.length});
    }
   }
   const f={status:"complete",N:1,R:1n,focus:null,history:[{numerators:[0n],denominator:1n,label:[1]}],records:[{slot:1,demand:1n,relative:[],witness:[null,1n]}]};
   let p=K.encode(f).payload,mal=[];
   for(let i=0;i<p.length;i++)mal.push(p.slice(0,i));
   let bad=p.slice();bad[0]=0;mal.push(bad);bad=p.slice();bad[3]=3;mal.push(bad);
   bad=new Uint8Array(p.length+1);bad.set(p);mal.push(bad);
   // Extend dimension varint (byte offset 4) by a zero continuation.
   bad=new Uint8Array(p.length+1);bad.set(p.slice(0,4));bad[4]=p[4]|128;bad[5]=0;bad.set(p.slice(5),6);mal.push(bad);
   const d=K.decode(p),span=d.recordSpans[0],h=d.historySpans[0];
   bad=p.slice();bad[span[0]+1]=0;mal.push(bad); // missing anchor
   bad=p.slice();bad[span[0]+1]|=128;mal.push(bad); // mask padding
   bad=p.slice();bad[span[1]-1]=3;mal.push(bad); // out-of-range demand
   bad=p.slice();bad[h[0]]=0;mal.push(bad); // zero denominator
   for(let q of mal){let rejected=false;try{K.decode(q)}catch(e){rejected=String(e).startsWith("Error: codec:")}ck(rejected,"malformed accepted");stats.malformed_rejects++}
   // Unknown is preserved, never silently upgraded by decoding.
   let unknown={...f,status:"unknown"};ck(K.decode(K.encode(unknown).payload).frontier.status==="unknown","status preserved");
  }
  return {audit,stress,stats}
 }
 function campaign(){
  const roots=Array.from({length:16},(_,i)=>base.makeRoot(38020100+i)),arms=["point","transport","scoped","universal","cap_band","DP"],rows=[],teachers=[],aud=codecAudit(),refChecks={epochs:0};
  aud.stress();
  for(let format of formats)for(let cap of caps)for(let root of roots){
   const d=teacher(root,format,cap,aud.audit);teachers.push({seed:root.seed,format,cap,states:d.states.length,transitions:d.transitions,work:d.work,leaves:d.leaves,optimal:d.top.value});
   for(let arm of arms)rows.push(policy(root,format,cap,arm,d,{audit:aud.audit}));
   // JSON implementation must preserve old reference logical action
   // semantics for a whole fixed-policy trajectory, not merely final labels.
   if(format==="json"){
    let c=C(G,S,{cacheCap:cap}),old={cache:null,lastFallback:0},fresh=init();
    for(let e of root.epochs){let a=old.cache?"T":"U",u=c.execute(root,e,old,a),v=execute(root,e,fresh,a,format,cap);
     for(let k of ["work","nodes","correct","requests","cache_bytes","peak_candidate_bytes","build_failures"])ck(u.work[k]===v.work[k],"JSON reference cost parity "+k);
     old=u.next;fresh=v.next;refChecks.epochs++
    }
   }
  }
  const summary=[];
  for(let format of formats)for(let cap of caps)for(let arm of arms){let r=rows.filter(x=>x.format===format&&x.cap===cap&&x.arm===arm),v=aggregate(r.map(({seed,cap,regret,...x})=>x));summary.push({format,cap,arm,roots:r.length,...v,regret:sum(r,"regret")})}
  return {scope:"public exact serialization engineering pilot; retained payload bytes, logical work proxy and codec counts; no resident RAM or speed claim",codec:aud.stats,reference:refChecks,summary,teachers,rows}
 }
 return {campaign,policy,execute,makeRoot:base.makeRoot,codecAudit}
};
export {compactControl380};
import {pathToFileURL} from 'node:url';
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){const r=compactControl380(fastEnvelope380(),sliceBisection380(),frontierControl380,witnessCodec380()).campaign();console.log(JSON.stringify(process.argv.includes('--summary')?{scope:r.scope,codec:r.codec,reference:r.reference,summary:r.summary,teachers:r.teachers}:r,null,2));}
