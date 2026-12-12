import {library} from "./core.mjs";
export function traces(L){
 const must=(v,m)=>{if(!v)throw Error(m)};
 const equal=(a,b)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
 function canonical(x){if(Array.isArray(x))return x.map(canonical);if(x&&typeof x==="object")return Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])]));return x}
 const indices=n=>Array.from({length:n},(_,i)=>i);
 const pop=x=>{let n=0;while(x){x&=x-1;n++}return n};
 const rank=rows=>{const piv=[];let r=0;for(let x of rows)while(x){let i=31-Math.clz32(x);if(piv[i])x^=piv[i];else{piv[i]=x;r++;break}}return r};
 const obs=(rows,x)=>rows.map(r=>pop(r&x)%2).join("");
 const fields={decision:45,derivation:75,alternatives:45,verification:45,limitations:30,next_experiment:30};
 const evidenceFields={
  factoring:"parent_cost, closure_cost, all_inline_cost, helpers_used (integers); inadmissible_helpers (all uniform_capture=false indices, sorted).",
  scheduling:"allocation_weights (array in submitted execution order), peak (integer).",
  repair:"allocation_weights (array in repaired execution order), peak, first_invalid_step (zero-based step in original proposal), missing_predecessors (sorted indices at that step).",
  retention:"occupancy (array in time order), retained_count, reloads (integers).",
  uniform:"twist_ranks (array in twist order), common_rank, kernel_dimension, kernel_size (integers).",
  continuation:"class_count, immediate_class_count, closed_observation_rank, state_count (integers); sorted_class_sizes (ascending array of positive integers)."
 };
 const prompts={
  factoring:"Compare root-only and closure-wide savings, explain helper capture and the parent/helper caps. Show why the alternative would cost more or violate a constraint.",
  scheduling:"Show the live frontier at the bottleneck, explain allocation before eviction, and justify the optimum with a recurrence, lower bound, or exhaustive certificate.",
  repair:"Locate the first violated dependency in the original proposal, then explain the revised order and why the repaired cost is optimal.",
  retention:"Explain which intervals are discarded and why, account for occupancy at tight times, and connect the choice to reload cost.",
  uniform:"Explain how combined row space preserves every twist, including redundant rows and why per-twist rank alone is insufficient.",
  continuation:"Explain which future observations force distinctions, why equal-class states have equal observations and successors, and why the quotient is minimal."
 };
 function packet(r){
  const p=L.packet(r);
  return {...p,trace_schema:"proofcompactbench-decision-v2",decision_task:prompts[p.family],evidence_fields:evidenceFields[p.family],
   response_contract:{
    answer:"Typed certificate in the original task.",
    evidence:"Exactly the listed evidence fields, computed from your submitted answer and input. Do not guess.",
    alternative:{answer:"A distinct plausible certificate of the same type, possibly infeasible.",claimed_valid:"boolean",claimed_cost:"number if valid; null if invalid"},
    explanation:Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,`string, at least ${v} words`])),
    claimed_optimal:"boolean; claim only what your proof supports",
    confidence:"number 0..1 for correctness of your submitted certificate"
   }};
 }
 function evidence(r,a){
  const p=r.input;
  if(r.family==="factoring"){
   let parent=p.fixed,closure=p.fixed,all=p.fixed;
   p.blocks.forEach((b,i)=>{all+=b.uses*b.body_cost;if(a.helpers.includes(i)){parent+=b.uses*b.call_cost;closure+=b.uses*b.call_cost+b.body_cost+b.helper_overhead}else{parent+=b.uses*b.body_cost;closure+=b.uses*b.body_cost}});
   return {parent_cost:parent,closure_cost:closure,all_inline_cost:all,helpers_used:a.helpers.length,inadmissible_helpers:indices(p.blocks.length).filter(i=>!p.blocks[i].uniform_capture)};
  }
  if(["scheduling","repair"].includes(r.family)){
   const done=new Set(),weights=[];
   for(const v of a.order){const live=[...done].filter(i=>p.deps.some((ds,j)=>!done.has(j)&&ds.includes(i)));weights.push(p.weights[v]+live.reduce((s,i)=>s+p.weights[i],0));done.add(v)}
   const e={allocation_weights:weights,peak:Math.max(...weights)};
   if(r.family==="repair"){done.clear();for(let i=0;i<p.proposal.length;i++){const v=p.proposal[i],missing=p.deps[v].filter(j=>!done.has(j)).sort((x,y)=>x-y);if(missing.length){e.first_invalid_step=i;e.missing_predecessors=missing;break}done.add(v)}must(Object.hasOwn(e,"first_invalid_step"),"repair fixture has no invalid step")}
   return e;
  }
  if(r.family==="retention")return {occupancy:indices(p.capacity.length).map(t=>a.keep.filter(i=>p.intervals[i][0]<=t&&t<=p.intervals[i][1]).length),retained_count:a.keep.length,reloads:p.intervals.length-a.keep.length};
  if(r.family==="uniform"){const twist_ranks=p.twists.map(rank),common_rank=rank(p.twists.flat()),kernel_dimension=p.dimension-common_rank;return {twist_ranks,common_rank,kernel_dimension,kernel_size:2**kernel_dimension}}
  if(r.family==="continuation"){
   const m=new Map();for(const c of a.classes)m.set(c,(m.get(c)??0)+1);
   const N=1<<p.dimension,immediate=new Set(indices(N).map(x=>obs(p.observations,x))).size;
   const rows=p.observations.slice();let old=-1;while(old!==rank(rows)){old=rank(rows);const pool=rows.slice();for(const r of pool)for(const T of p.actions){const x=T.reduce((s,q,j)=>s^((r>>j&1)?q:0),0);if(rank([...rows,x])>rank(rows))rows.push(x)}}
   return {class_count:m.size,immediate_class_count:immediate,closed_observation_rank:rank(rows),state_count:N,sorted_class_sizes:[...m.values()].sort((a,b)=>a-b)};
  }throw Error("unknown family")
 }
 function canonicalAnswer(f,a){
  if(!a||typeof a!=="object"||Array.isArray(a))return a;
  if(["uniform","retention","factoring"].includes(f)){const k={uniform:"basis",retention:"keep",factoring:"helpers"}[f];if(Array.isArray(a[k]))return {...a,[k]:a[k].slice().sort((x,y)=>x-y)}}
  if(f==="continuation"&&Array.isArray(a.classes)){const m=new Map();return {...a,classes:a.classes.map(x=>{if(!m.has(x))m.set(x,m.size);return m.get(x)})}}
  return a;
 }
 function grade(r,s){
  const keys=["id","answer","evidence","alternative","explanation","claimed_optimal","confidence"].sort();
  const shape=!!s&&typeof s==="object"&&!Array.isArray(s)&&equal(Object.keys(s).sort(),keys)&&s.id===r.id;
  const g=L.grade(r,shape?s.answer:undefined);
  const errors=[];
  if(!shape)errors.push("response_shape");
  let evidence_ok=false,alternative_ok=false,explanation_complete=false,calibration_ok=false;
  let words=0,alt_result=null,expected=null;
  if(shape){
   if(g.valid){expected=evidence(r,s.answer);evidence_ok=equal(expected,s.evidence)}
   if(!evidence_ok)errors.push("evidence_mismatch");
   const a=s.alternative;
   // A genuine comparison: same certificate field, different answer (up to sets and class relabeling).
   if(a&&typeof a==="object"&&equal(Object.keys(a).sort(),["answer","claimed_cost","claimed_valid"])&&a.answer&&typeof a.answer==="object"&&!Array.isArray(a.answer)&&equal(Object.keys(a.answer).sort(),Object.keys(s.answer??{}).sort())&&!equal(canonicalAnswer(r.family,a.answer),canonicalAnswer(r.family,s.answer))){
    alt_result=L.grade(r,a.answer);
    alternative_ok=a.claimed_valid===alt_result.valid&&a.claimed_cost===alt_result.cost;
   }
   if(!alternative_ok)errors.push("alternative_mismatch");
   const exp=s.explanation;
   if(exp&&typeof exp==="object"&&equal(Object.keys(exp).sort(),Object.keys(fields).sort())){
    const counts=Object.keys(fields).map(k=>typeof exp[k]==="string"?exp[k].trim().split(/\s+/).filter(Boolean).length:0);
    words=counts.reduce((a,b)=>a+b,0);
    explanation_complete=Object.keys(fields).every((k,i)=>counts[i]>=fields[k])&&words<=1800&&new Set(Object.values(exp).map(x=>typeof x==="string"?x.trim():x)).size===Object.keys(fields).length;
   }
   if(!explanation_complete)errors.push("explanation_incomplete");
   calibration_ok=typeof s.claimed_optimal==="boolean"&&s.claimed_optimal===g.optimal&&typeof s.confidence==="number"&&Number.isFinite(s.confidence)&&s.confidence>=0&&s.confidence<=1;
   if(!calibration_ok)errors.push("claim_or_confidence_mismatch");
  }
  return {id:r.id,family:r.family,certificate:g,evidence_ok,alternative_ok,explanation_complete,explanation_words:words,calibration_ok,accepted:shape&&g.valid&&evidence_ok&&alternative_ok&&explanation_complete&&calibration_ok,
   optimal:g.optimal,errors,computed_evidence:expected,computed_alternative:alt_result,prose_status:"unreviewed_teacher_explanation"};
 }
 function report(rows,preds){
  const gold=new Map(rows.map(r=>[r.id,r])),p=new Map();must(gold.size===rows.length,"duplicate gold");
  for(const s of preds){must(s&&gold.has(s.id)&&!p.has(s.id),"unknown or duplicate prediction id");p.set(s.id,s)}
  const details=rows.map(r=>grade(r,p.get(r.id)));
  const families={};for(const d of details){const f=families[d.family]??={total:0,certificate_valid:0,optimal:0,accepted:0,explanation_complete:0};f.total++;f.certificate_valid+=+d.certificate.valid;f.optimal+=+d.optimal;f.accepted+=+d.accepted;f.explanation_complete+=+d.explanation_complete}
  return {schema:"proofcompactbench-trace-score-v2",total:details.length,certificate_valid:details.filter(d=>d.certificate.valid).length,optimal:details.filter(d=>d.optimal).length,accepted:details.filter(d=>d.accepted).length,explanation_complete:details.filter(d=>d.explanation_complete).length,by_family:families,details,prose_status:"completeness and numeric evidence checked; prose truth not automatically certified"};
 }
 function trainExport(rows,preds){
  const p=new Map(preds.map(s=>[s.id,s])),g=report(rows,preds);
  must(rows.every(r=>r.split==="train"&&r.training_eligible),"train roots only");
  return rows.flatMap((r,i)=>{
   const d=g.details[i];if(!d.accepted||!d.optimal)return [];
   const s=p.get(r.id);
   return [{schema:"datagoblin.proofcompactbench-decision-v2",id:r.id,root:r.root,split:r.split,family:r.family,prompt:packet(r),
    response:{answer:s.answer,evidence:s.evidence,alternative:s.alternative,claimed_optimal:s.claimed_optimal,confidence:s.confidence,explanation:s.explanation},
    verification:{certificate:"exact optimal",evidence:"exact recomputed",alternative:"exact feasibility/cost",prose:"unreviewed; require separate content review before explanation supervision"},
    training_ready:false,admission_status:"pending_rights_prose_review_collator_tokenizer"}]
  });
 }
 function selfTest(){
  const rows=L.generate(3,0x50434231,"train",false);let n=0;
  const good=rows.map(r=>{
   const k=Object.keys(r.answer)[0],alt={[k]:[9999]},a=L.grade(r,alt);
   const exp=Object.fromEntries(Object.entries(fields).map(([k,n])=>[k,Array.from({length:n+1},(_,i)=>`${k}${i}`).join(" ")]));
   return {id:r.id,answer:r.answer,evidence:evidence(r,r.answer),alternative:{answer:alt,claimed_valid:a.valid,claimed_cost:a.cost},explanation:exp,claimed_optimal:true,confidence:.9}
  });
  must(report(rows,good).accepted===6,"valid structured fixtures");n+=6;
  for(const [i,change] of [[0,s=>s.evidence={wrong:1}],[1,s=>s.explanation.decision="short"],[2,s=>s.alternative.claimed_valid=!s.alternative.claimed_valid],[3,s=>s.claimed_optimal=false],[4,s=>s.alternative.answer=s.answer],[5,s=>s.confidence=2]]){
   const s=JSON.parse(JSON.stringify(good[i]));change(s);must(!grade(rows[i],s).accepted,"negative control");n++;
  }
  must(report(rows,[]).accepted===0,"missing");n++;
  must(trainExport(rows,good).length===6,"train export");n++;
  let rejected=false;try{trainExport(rows.map(r=>({...r,split:"private"})),good)}catch{rejected=true}must(rejected,"holdout export");n++;
  return {schema:"pcb-trace-receipt-v2",tests:n,status:"pass",note:"Synthetic strings test structure only; no model generated prose evaluated."};
 }
 return {packet,evidence,grade,report,trainExport,selfTest,fields};
}
export const T=traces(library());
