// EXTREMAL-19 canonical self-contained binary frontier receipt, Node >=18.
export const witnessCodec380=function witnessCodec380(){
 const ck=(v,m)=>{if(!v)throw Error("codec: "+m)},MAX_N=4096;
 const serial=x=>JSON.stringify(x,(_,v)=>typeof v==="bigint"?String(v):v);
 const receipt=f=>({status:f.status,N:f.N,R:f.R,focus:f.focus,history:f.history,records:f.records});
 const same=(a,b)=>serial(a)===serial(b);
 const zig=x=>x>=0n?2n*x:-2n*x-1n,unzig=x=>x%2n===0n?x/2n:-(x+1n)/2n;
 const maskBytes=n=>Math.ceil(n/8),bit=(m,i)=>(m>>BigInt(i)&1n)===1n;
 function mask(indices){let m=0n;for(let i of indices)m|=1n<<BigInt(i);return m}
 function lenU(x){ck(typeof x==="bigint"&&x>=0n,"unsigned integer");let n=1;while(x>=128n){x>>=7n;n++}return n}
 function domain(f){
  ck(f&&["complete","unknown"].includes(f.status)&&Number.isInteger(f.N)&&f.N>=1&&f.N<=MAX_N&&typeof f.R==="bigint"&&f.R>=0n,"header");
  ck(f.focus===null||Array.isArray(f.focus)&&f.focus.every((i,k)=>Number.isInteger(i)&&i>=0&&i<f.N&&(k===0||f.focus[k-1]<i)),"sorted unique focus");
  ck(Array.isArray(f.history)&&Array.isArray(f.records),"arrays");
 }
 function qValid(q,N){ck(q&&Array.isArray(q.numerators)&&q.numerators.length===N&&q.numerators.every(v=>typeof v==="bigint")&&typeof q.denominator==="bigint"&&q.denominator>0n&&Array.isArray(q.label)&&q.label.length===N&&q.label.every(v=>v===1||v===-1),"history row")}
 function record(N,R,focus,slot,witness){
  ck(Number.isInteger(slot)&&slot>=0&&slot<2*N&&(focus===null||!focus.includes(slot>>1)),"anchor slot");
  ck(Array.isArray(witness)&&witness.length===2*N&&witness.every(v=>v===null||typeof v==="bigint"&&v>=-R&&v<=R)&&witness[slot]!==null,"witness domain");
  const demand=witness[slot],relative=[];
  for(let i=0;i<2*N;i++)if((i>>1)!==(slot>>1)&&(focus===null||focus.includes(i>>1)))relative.push([i,witness[i]===null?null:witness[i]-demand]);
  return {slot,demand,relative,witness}
 }
 function rowValid(r,f){let a=record(f.N,f.R,f.focus,r.slot,r.witness);ck(a.demand===r.demand&&same(a.relative,r.relative),"derived fields mismatch")}
 function writer(out=null){
  let p=0,ints=0;
  const byte=v=>{ck(Number.isInteger(v)&&v>=0&&v<=255,"byte");if(out){ck(p<out.length,"write overflow");out[p]=v}p++};
  function u(x){ck(typeof x==="bigint"&&x>=0n,"unsigned");ints++;while(x>=128n){byte(Number(x&127n)|128);x>>=7n}byte(Number(x))}
  function bits(m,n){ck(m>=0n&&m<(1n<<BigInt(n)),"mask range");for(let i=0;i<maskBytes(n);i++){byte(Number(m&255n));m>>=8n}}
  function raw(a){if(out){ck(p+a.length<=out.length,"copy overflow");out.set(a,p)}p+=a.length}
  return {byte,u,bits,raw,size:()=>p,ints:()=>ints}
 }
 function header(w,f){
  w.byte(0x46);w.byte(0x33);w.byte(1);w.byte(f.status==="complete"?0:1);
  w.u(BigInt(f.N));w.u(f.R);w.byte(f.focus===null?0:1);if(f.focus!==null)w.bits(mask(f.focus),f.N);
  w.u(BigInt(f.history.length))
 }
 function historyRow(w,q,N){w.u(q.denominator);for(let x of q.numerators)w.u(zig(x));w.bits(mask(q.label.flatMap((z,i)=>z===1?[i]:[])),N)}
 function witnessRow(w,r,N,R){w.u(BigInt(r.slot));w.bits(mask(r.witness.flatMap((a,i)=>a===null?[]:[i])),2*N);for(let a of r.witness)if(a!==null)w.u(a+R)}
 function historyEq(a,b){return a.denominator===b.denominator&&a.numerators.every((x,i)=>x===b.numerators[i])&&a.label.every((x,i)=>x===b.label[i])}
 // prior is an actual decoder receipt from this codec, used only for
 // unchanged encoded rows. All reused bytes remain in the new payload.
 function plan(f,prior=null){
  domain(f);let w=writer(),stats={history_hits:0,record_hits:0,history_rows:f.history.length,records:f.records.length,reused_bytes:0,measured_ints:0,metadata_bytes:0,row_bytes:0,validated_records:0,validated_history:0};
  const old=prior&&prior.frontier.N===f.N&&prior.frontier.R===f.R?prior:null;
  const oldRecords=new Map();if(old)old.frontier.records.forEach((r,i)=>oldRecords.set(r,old.recordSpans[i]));
  header(w,f);let meta=w.size(),hs=[],rs=[];
  function add(span,fn){
   let start=w.size();if(span){let raw=old.payload.subarray(span[0],span[1]);w.raw(raw);stats.reused_bytes+=raw.length;return {raw,length:raw.length}}
   fn(w);return {raw:null,length:w.size()-start}
  }
  for(let i=0;i<f.history.length;i++){
   let q=f.history[i];qValid(q,f.N);stats.validated_history++;
   let hit=old&&i<old.frontier.history.length&&historyEq(q,old.frontier.history[i]);
   if(hit)stats.history_hits++;hs.push(add(hit?old.historySpans[i]:null,v=>historyRow(v,q,f.N)))
  }
  const before=w.size();w.u(BigInt(f.records.length));meta+=w.size()-before;
  for(let r of f.records){rowValid(r,f);stats.validated_records++;let span=oldRecords.get(r);if(span)stats.record_hits++;rs.push(add(span,v=>witnessRow(v,r,f.N,f.R)))}
  stats.measured_ints=w.ints();stats.metadata_bytes=meta;stats.row_bytes=w.size()-meta;
  return {length:w.size(),hs,rs,stats}
 }
 function encode(f,{prior=null,cap=Infinity,planned=null}={}){
  let p=planned??plan(f,prior);ck(Number.isSafeInteger(p.length)&&p.length>=0,"length");
  if(p.length>cap)return {status:"over_cap",length:p.length,payload:null,stats:{...p.stats,written_bytes:0,written_ints:0,copied_bytes:0}};
  let payload=new Uint8Array(p.length),w=writer(payload);header(w,f);
  for(let i=0;i<f.history.length;i++){let r=p.hs[i];if(r.raw)w.raw(r.raw);else historyRow(w,f.history[i],f.N)}
  w.u(BigInt(f.records.length));
  for(let i=0;i<f.records.length;i++){let r=p.rs[i];if(r.raw)w.raw(r.raw);else witnessRow(w,f.records[i],f.N,f.R)}
  ck(w.size()===p.length,"length parity");
  return {status:"encoded",length:p.length,payload,stats:{...p.stats,written_bytes:p.length,written_ints:w.ints(),copied_bytes:p.stats.reused_bytes}}
 }
 function decode(payload){
  ck(payload instanceof Uint8Array,"payload type");let p=0,ints=0;
  function byte(){ck(p<payload.length,"truncated");return payload[p++]}
  function u(){ints++;let x=0n,shift=0n,n=0;while(true){let b=byte();n++;x|=BigInt(b&127)<<shift;if(!(b&128)){ck(n===1||b!==0,"noncanonical varint");return x}shift+=7n}}
  function count(x,max,msg){ck(x<=BigInt(max),"count "+msg);return Number(x)}
  function bits(n){let m=0n;for(let i=0;i<maskBytes(n);i++)m|=BigInt(byte())<<BigInt(8*i);ck(m<(1n<<BigInt(n)),"nonzero mask padding");return m}
  ck(byte()===0x46&&byte()===0x33&&byte()===1,"magic/version");
  let st=byte();ck(st===0||st===1,"status");
  const N=count(u(),MAX_N,"dimension");ck(N>=1,"dimension");
  const R=u(),tag=byte();ck(tag===0||tag===1,"scope tag");let focus=null;
  if(tag===1){let m=bits(N);focus=Array.from({length:N},(_,i)=>i).filter(i=>bit(m,i))}
  const n=count(u(),payload.length,"history"),history=[],historySpans=[];
  for(let k=0;k<n;k++){
   let start=p,denominator=u();ck(denominator>0n,"zero denominator");
   let numerators=Array.from({length:N},()=>unzig(u())),m=bits(N),label=Array.from({length:N},(_,i)=>bit(m,i)?1:-1);
   history.push({numerators,denominator,label});historySpans.push([start,p])
  }
  const m=count(u(),payload.length,"records"),records=[],recordSpans=[];
  for(let k=0;k<m;k++){
   let start=p,slot=count(u(),2*N-1,"anchor"),support=bits(2*N),witness=Array(2*N).fill(null);
   ck(bit(support,slot),"absent anchor");
   for(let i=0;i<2*N;i++)if(bit(support,i)){let a=u();ck(a<=2n*R,"demand range");witness[i]=a-R}
   records.push(record(N,R,focus,slot,witness));recordSpans.push([start,p])
  }
  ck(p===payload.length,"trailing bytes");
  const frontier={status:st===0?"complete":"unknown",N,R,focus,history,records};
  return {frontier,payload,historySpans,recordSpans,stats:{read_bytes:p,read_ints:ints,decoded_records:m,decoded_history:n}}
 }
 function minBytes(N,R,history,focus,knownAnchors){
  const f={status:"complete",N,R,history,focus,records:[]};domain(f);
  let w=writer();header(w,f);for(let q of history){qValid(q,N);historyRow(w,q,N)}
  const js=[...new Set(knownAnchors)].filter(j=>focus===null||!focus.includes(j>>1));w.u(BigInt(js.length));
  for(let j of js){ck(Number.isInteger(j)&&j>=0&&j<2*N,"known anchor");w.u(BigInt(j));w.bits(1n<<BigInt(j),2*N);w.u(0n)}
  return w.size()
 }
 // Internal trusted packed-repair assembler. Raw spans must come from
 // a validated immutable prior view of the same N/R and matching literal
 // history. The caller proves complete anchor coverage. This routine
 // does not certify the completeness of arbitrary supplied raw spans.
 function encodeParts(f,parts,oldHistory=[],{cap=Infinity}={}){
  domain(f);ck(Array.isArray(parts)&&Array.isArray(oldHistory),"parts");
  let stats={history_hits:0,record_hits:0,history_rows:f.history.length,records:parts.length,reused_bytes:0,measured_ints:0,metadata_bytes:0,row_bytes:0,validated_records:0,validated_history:0};
  let last=-1;
  for(const part of parts){
   ck(Number.isInteger(part.slot)&&part.slot>=last&&part.slot>=0&&part.slot<2*f.N&&(f.focus===null||!f.focus.includes(part.slot>>1)),"part slot/order");
   last=part.slot;
   if(part.raw!==undefined&&part.raw!==null){ck(part.raw instanceof Uint8Array&&part.raw.length>0,"part span");stats.record_hits++;stats.reused_bytes+=part.raw.length}
   else{ck(part.record&&part.record.slot===part.slot,"part record");rowValid(part.record,f);stats.validated_records++}
  }
  for(let i=0;i<f.history.length;i++){
   qValid(f.history[i],f.N);stats.validated_history++;
   if(oldHistory[i]){ck(oldHistory[i] instanceof Uint8Array,"history span");stats.history_hits++;stats.reused_bytes+=oldHistory[i].length}
  }
  function write(w){
   header(w,f);let meta=w.size();
   for(let i=0;i<f.history.length;i++){let r=oldHistory[i];if(r)w.raw(r);else historyRow(w,f.history[i],f.N)}
   let before=w.size();w.u(BigInt(parts.length));meta+=w.size()-before;
   for(let r of parts){if(r.raw)w.raw(r.raw);else witnessRow(w,r.record,f.N,f.R)}
   return meta
  }
  let plan=writer(),meta=write(plan),length=plan.size();
  stats.measured_ints=plan.ints();stats.metadata_bytes=meta;stats.row_bytes=length-meta;
  ck(Number.isSafeInteger(length),"parts length");
  if(length>cap)return {status:"over_cap",length,payload:null,stats:{...stats,written_bytes:0,written_ints:0,copied_bytes:0}};
  let payload=new Uint8Array(length),w=writer(payload);write(w);ck(w.size()===length,"parts size parity");
  return {status:"encoded",length,payload,stats:{...stats,written_bytes:length,written_ints:w.ints(),copied_bytes:stats.reused_bytes}}
 }
 return {receipt,serial,same,plan,encode,decode,minBytes,lenU,encodeParts}
};
