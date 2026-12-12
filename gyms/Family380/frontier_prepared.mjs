// EXTREMAL-23 prepared expanded exact frontier execution.
export const preparedFrontier380=function preparedFrontier380(){
 const ck=(v,m)=>{if(!v)throw Error("prepared: "+m)};
 function prepare(f,trace=null,{memoSuffix=false}={}){
  const {N,R,status}=f,scope=f.focus===null?null:new Set(f.focus);
  ck(Number.isInteger(N)&&N>0&&typeof R==="bigint"&&R>=0n&&["complete","unknown"].includes(status),"domain");
  ck(Array.isArray(f.history)&&Array.isArray(f.records),"receipt");
  ck(trace===null||Array.isArray(trace)&&trace.length>=f.history.length,"history truncated");
  const stats={prefix_checks:0,prepared_suffix_rows:0,lookup_calls:0,focus_slot_tests:0,actual_suffix_checks:0,suffix_slot_tests:0,suffix_memo_hits:0,suffix_memo_misses:0,witness_returns:0};
  function query(q,label=false){
   const p=q.numerators??q.price2,D=BigInt(q.denominator??2);
   ck(Array.isArray(p)&&p.length===N&&D>0n,"query domain");
   const y=p.map(BigInt);
   if(label)ck(Array.isArray(q.label)&&q.label.length===N&&q.label.every(z=>z===1||z===-1),"label");
   const signed=Array(2*N);for(let i=0;i<N;i++){signed[2*i]=-y[i];signed[2*i+1]=y[i]}
   return {D,y,signed,label:label?q.label.slice():null};
  }
  if(trace!==null)for(let k=0;k<f.history.length;k++){
   const a=query(f.history[k],true),b=query(trace[k],true);
   for(let i=0;i<N;i++){stats.prefix_checks++;ck(a.y[i]*b.D===b.y[i]*a.D,"history prefix price mismatch");ck(a.label[i]===b.label[i],"history prefix label mismatch")}
  }
  const suffix=trace===null?[]:trace.slice(f.history.length).map(q=>query(q,true));stats.prepared_suffix_rows=suffix.length;
  const memo=memoSuffix&&suffix.length?Array(f.records.length).fill(null):null;
  function matches(F){return Array.isArray(F)&&new Set(F).size===F.length&&F.every(i=>Number.isInteger(i)&&i>=0&&i<N)&&(scope===null||F.length===scope.size&&F.every(i=>scope.has(i)))}
  function valid(r,Q){
   stats.actual_suffix_checks++;
   let top=null,wrong=false;
   for(let j=0;j<2*N;j++){
    const a=r.witness[j];if(a===null)continue;
    stats.suffix_slot_tests++;
    const v=Q.D*a-Q.signed[j],bad=(j&1?1:-1)*Q.label[j>>1]!==1;
    if(top===null||v>top){top=v;wrong=bad}else if(v===top&&bad)wrong=true
   }
   return top===null||top<0n||!wrong;
  }
  function suffixResult(r,k){
   if(memo!==null&&memo[k]!==null){stats.suffix_memo_hits++;return memo[k]}
   if(memo!==null)stats.suffix_memo_misses++;
   let checks=0,ok=true;
   for(const q of suffix){checks++;if(!valid(r,q)){ok=false;break}}
   const result={valid:ok,checks};if(memo!==null)memo[k]=result;
   return result
  }
  function lookup(q,F,{witness=true}={}){
   ck(matches(F),"focus mismatch");
   const Q=query(q),set=new Set(F);stats.lookup_calls++;
   let checks=0,stale=0,suffix_checks=0;
   function result(o){return trace===null?{...o,checks}:{...o,checks,stale,suffix_checks}}
   for(let k=0;k<f.records.length;k++){
    const r=f.records[k],j=r.slot;
    if(set.has(j>>1))continue;checks++;
    const anchor=Q.D*r.demand-Q.signed[j];if(anchor<=0n)continue;
    let dominates=true;
    for(let [i,v] of r.relative){
     if(!set.has(i>>1)||v===null)continue;stats.focus_slot_tests++;
     if(Q.D*v>=Q.signed[i]-Q.signed[j]){dominates=false;break}
    }
    if(!dominates)continue;
    let s=suffixResult(r,k);suffix_checks+=s.checks;
    if(!s.valid){stale++;continue}
    const answer={status:"counterexample",slot:j};
    if(witness){answer.witness=r.witness;stats.witness_returns++}
    return result(answer)
   }
   return result({status:status==="complete"&&stale===0?"certified":"unknown"})
  }
  return {N,R,focus:f.focus,status,historyLength:f.history.length,matches,lookup,stats};
 }
 return {prepare}
};
