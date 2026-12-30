// EXTREMAL-20 direct validated F3/v1 packed dominance and transport.
export const packedFrontier380=function packedFrontier380(){
 const ck=(v,m)=>{if(!v)throw Error("packed: "+m)},MAX=BigInt(Number.MAX_SAFE_INTEGER),MAX_N=4096;
 const masks=n=>Math.ceil(n/8),unzig=x=>x%2n===0n?x/2n:-(x+1n)/2n;
 function open(payload,trace=null,{numberPath=true,indexed=false,memoSuffix=false}={}){
  ck(payload instanceof Uint8Array,"payload");ck(!memoSuffix||indexed,"memo requires sparse index");
  let p=0,ints=0;
  function byte(){ck(p<payload.length,"truncated");return payload[p++]}
  function u(){ints++;let x=0n,shift=0n,k=0;while(true){let b=byte();k++;x|=BigInt(b&127)<<shift;if(!(b&128)){ck(k===1||b!==0,"noncanonical varint");return x}shift+=7n}}
  function count(x,max,msg){ck(x<=BigInt(max),"count "+msg);return Number(x)}
  function mask(n){let at=p;for(let i=0;i<masks(n);i++)byte();if(n%8)ck((payload[p-1]>>(n%8))===0,"mask padding");return at}
  const bit=(at,i)=>(payload[at+(i>>3)]&(1<<(i&7)))!==0;
  const statusCode=()=>{let s=byte();ck(s===0||s===1,"status");return s===0?"complete":"unknown"};
  ck(byte()===0x46&&byte()===0x33&&byte()===1,"magic/version");let status=statusCode(),N=count(u(),MAX_N,"dimension");ck(N>0,"dimension");
  let R=u(),tag=byte();ck(tag===0||tag===1,"scope tag");let scope=tag===1?mask(N):null;
  const focus=scope===null?null:Array.from({length:N},(_,i)=>i).filter(i=>bit(scope,i));
  const n=count(u(),payload.length,"history"),historySpans=[];ck(trace===null||Array.isArray(trace)&&trace.length>=n,"history truncated");
  const stats={open_bytes:0,open_ints:0,indexed_records:0,prefix_checks:0,lookup_calls:0,lookup_bytes:0,lookup_ints:0,focus_slot_tests:0,suffix_slot_tests:0,materializations:0,number_calls:0,bigint_calls:0,number_suffix_scans:0,bigint_suffix_scans:0,indexed_slots:0,index_bytes:0,index_bigint_values:0,index_slot_reads:0,suffix_memo_hits:0,suffix_memo_misses:0,actual_suffix_checks:0};
  const abs=x=>x<0n?-x:x;
  function query(q,labels=false){
   ck(q&&Array.isArray(q.numerators??q.price2)&&(q.numerators??q.price2).length===N,"query dimension");
   const num=(q.numerators??q.price2).map(BigInt),D=BigInt(q.denominator??2);ck(D>0n,"denominator");
   if(labels)ck(Array.isArray(q.label)&&q.label.length===N&&q.label.every(v=>v===-1||v===1),"label shape");
   const fast=numberPath&&2n*R<=MAX&&D<=MAX&&num.every(v=>abs(v)<=MAX&&D*R+abs(v)<=MAX);
   let signed=Array.from({length:2*N},(_,j)=>j&1?num[j>>1]:-num[j>>1]);
   if(fast)signed=signed.map(Number);
   return {D:fast?Number(D):D,signed,fast,label:labels?q.label.slice():null,rawD:D,rawNum:num}
  }
  for(let k=0;k<n;k++){
   let hStart=p,identical=true;const D=u();ck(D>0n,"history denominator");
   let q=trace===null?null:query(trace[k],true);if(q&&q.rawD!==D)identical=false;
   for(let i=0;i<N;i++){let x=unzig(u());if(q){stats.prefix_checks++;ck(x*q.rawD===q.rawNum[i]*D,"history prefix price mismatch");if(x!==q.rawNum[i])identical=false}}
   let at=mask(N);
   if(q)for(let i=0;i<N;i++)ck((bit(at,i)?1:-1)===q.label[i],"history prefix label mismatch");
   historySpans.push(q&&identical?[hStart,p]:null);
  }
  const m=count(u(),payload.length,"records"),index=[];
  for(let k=0;k<m;k++){
   let rowStart=p,slot=count(u(),2*N-1,"anchor"),support=mask(2*N);
   ck((scope===null||!bit(scope,slot>>1))&&bit(support,slot),"anchor domain");
   let start=p,anchor=null,slots=indexed?[]:null,values=indexed?[]:null;
   for(let j=0;j<2*N;j++)if(bit(support,j)){
    let v=u();ck(v<=2n*R,"demand range");let a=v-R;
    if(j===slot)anchor=a;
    if(indexed){slots.push(j);values.push(a)}
   }
   const row={slot,support,rowStart,start,end:p,anchor};
   if(indexed){
    row.slots=Uint16Array.from(slots);stats.indexed_slots+=slots.length;stats.index_bytes+=row.slots.byteLength;
    if(R<=MAX){row.values=Float64Array.from(values,Number);row.numeric=true;stats.index_bytes+=row.values.byteLength}
    else{row.values=values;row.numeric=false;stats.index_bigint_values+=values.length}
    row.suffixMemo=null;
   }
   index.push(row);
  }
  ck(p===payload.length,"trailing bytes");
  stats.open_bytes=p;stats.open_ints=ints;stats.indexed_records=index.length;
  let suffix=trace===null?[]:trace.slice(n).map(q=>query(q,true));
  const Rn=2n*R<=MAX?Number(R):null;
  function matches(F){return Array.isArray(F)&&new Set(F).size===F.length&&F.every(i=>Number.isInteger(i)&&i>=0&&i<N)&&(focus===null||focus.length===F.length&&F.every(i=>bit(scope,i)))}
  // Visit only present entries, consuming canonical varints from the
  // already validated byte span. Early termination does not parse the tail.
  function scan(row,fast,fn){
   if(indexed){
    const ids=row.slots,vs=row.values;
    for(let k=0;k<ids.length;k++){
     stats.index_slot_reads++;
     const v=fast?(row.numeric?vs[k]:Number(vs[k])):row.numeric?BigInt(vs[k]):vs[k];
     if(fn(ids[k],v)===false)return false
    }return true
   }
   let p0=row.start;
   for(let base=0;base<masks(2*N);base++){
    let b=payload[row.support+base];stats.lookup_bytes++;
    while(b){let low=b&-b,j=8*base+31-Math.clz32(low);b^=low;
     let v=fast?0:0n,shift=0;
     while(true){let t=payload[p0++];stats.lookup_bytes++;if(fast)v+=(t&127)*2**shift;else v|=BigInt(t&127)<<BigInt(shift);if(!(t&128))break;shift+=7}
     stats.lookup_ints++;
     if(fn(j,fast?v-Rn:v-R)===false)return false;
    }
   }
   ck(p0===row.end,"record span mismatch");return true
  }
  function surplus(Q,j,a){return Q.D*a-Q.signed[j]}
  function suffixValid(row,Q){
   stats.actual_suffix_checks++;
   let top=null,bad=false;if(Q.fast)stats.number_suffix_scans++;else stats.bigint_suffix_scans++;
   scan(row,Q.fast,(j,a)=>{stats.suffix_slot_tests++;let v=surplus(Q,j,a),wrong=(j&1?1:-1)*Q.label[j>>1]!==1;
    if(top===null||v>top){top=v;bad=wrong}else if(v===top&&wrong)bad=true;
   });
   return top===null||top<0||!bad
  }
  function suffixResult(row){
   if(memoSuffix&&row.suffixMemo!==null){stats.suffix_memo_hits++;return row.suffixMemo}
   if(memoSuffix)stats.suffix_memo_misses++;
   let checks=0,valid=true;
   for(let t of suffix){checks++;if(!suffixValid(row,t)){valid=false;break}}
   const r={valid,checks};
   if(memoSuffix)row.suffixMemo=r;
   return r
  }
  function lookup(q,F,{witness=true}={}){
   ck(matches(F),"focus mismatch");const Q=query(q),set=new Set(F);stats.lookup_calls++;
   if(Q.fast)stats.number_calls++;else stats.bigint_calls++;
   let checks=0,stale=0,suffix_checks=0;
   function result(o){return trace===null?{...o,checks}:{...o,checks,stale,suffix_checks}}
   for(let row of index){
    if(set.has(row.slot>>1))continue;checks++;
    let M=surplus(Q,row.slot,Q.fast?Number(row.anchor):row.anchor);if(M<=0)continue;
    let dominates=scan(row,Q.fast,(j,a)=>{if(!set.has(j>>1))return;stats.focus_slot_tests++;if(surplus(Q,j,a)>=M)return false});
    if(!dominates)continue;
    let result0=suffixResult(row);suffix_checks+=result0.checks;
    if(!result0.valid){stale++;continue}
    let answer={status:"counterexample",slot:row.slot};
    if(witness){let a=Array(2*N).fill(null);scan(row,false,(j,v)=>{a[j]=v});stats.materializations++;answer.witness=a}
    return result(answer)
   }
   return result({status:status==="complete"&&stale===0?"certified":"unknown"})
  }
  // Same-scope repair: old complete anchor groups remain complete if
  // every retained witness passes the suffix. Preserve their raw rows.
  // Only surviving witnesses in dirty groups become graph seed objects.
  function repairPlan(target){
   ck(trace!==null&&status==="complete","repair requires complete prefix-bound prior");
   ck((target===null&&focus===null)||(target!==null&&focus!==null&&matches(target)),"repair scope mismatch");
   let dirty=new Set(),valid=[],suffixChecks=0,staleRecords=0,cleanRows=[],seeds=[],seedSpans=new Map(),materialized=0;
   const before={...stats};
   for(let row of index){
    let r=suffixResult(row);suffixChecks+=r.checks;
    if(r.valid)valid.push(row);else{dirty.add(row.slot);staleRecords++}
   }
   for(let row of valid){
    const raw=payload.subarray(row.rowStart,row.end);
    if(!dirty.has(row.slot)){cleanRows.push({slot:row.slot,raw});continue}
    let witness=Array(2*N).fill(null);scan(row,false,(j,v)=>{witness[j]=v});materialized++;
    const relative=[];for(let i=0;i<2*N;i++)if((i>>1)!==(row.slot>>1)&&(target===null||target.includes(i>>1)))relative.push([i,witness[i]===null?null:witness[i]-row.anchor]);
    const r={slot:row.slot,demand:row.anchor,relative,witness};seeds.push(r);seedSpans.set(r,raw);
   }
   const anchors=[...dirty].sort((a,b)=>a-b),eligible=target===null?2*N:2*(N-target.length);
   return {subsetPlan:{anchors,seeds,cleanCount:cleanRows.length},cleanRows,seedSpans,stats:{prior_records:index.length,retained_records:valid.length,stale_records:staleRecords,suffix_checks:suffixChecks,clean_anchors:eligible-anchors.length,dirty_anchors:anchors.length,repair_materializations:materialized,repair_read_bytes:stats.lookup_bytes-before.lookup_bytes,repair_read_ints:stats.lookup_ints-before.lookup_ints,repair_suffix_slot_tests:stats.suffix_slot_tests-before.suffix_slot_tests}};
  }
  function historyRows(){return historySpans.map(span=>span===null?null:payload.subarray(span[0],span[1]))}
  return {N,R,focus,status,historyLength:n,recordCount:m,matches,lookup,repairPlan,historyRows,stats};
 }
 return {open}
};
