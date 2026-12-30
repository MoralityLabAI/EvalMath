// Versioned packet-only correction. The frozen v2 generator and grader remain intact.
import {T} from "./trace_core.mjs";
import {library} from "./core.mjs";
const VERSION="proofcompactbench-decision-v2.1";
const allocation="allocation_weights (array of cumulative live weight at each allocation, in submitted order: weight of the new node PLUS the total weight of ALL previously allocated vertices whose consumers have not all executed; not raw node weights)";
const rule=" Allocate before release. After each allocation release any vertex whose last consumer has executed; a sink (no consumers) is released immediately after its own allocation. Only previously allocated live vertices count in the live sum.";
function packet(r){
 const p=T.packet(r);
 const schedule=p.family==="scheduling"||p.family==="repair";
 return {...p,trace_schema:VERSION,
  decision_task:p.decision_task+(schedule?rule:""),
  evidence_fields:schedule?p.evidence_fields.replace(/allocation_weights \(array in (submitted|repaired) execution order\)/,allocation):p.evidence_fields};
}
function trainExport(rows,preds){
 const byId=new Map(rows.map(r=>[r.id,r]));
 return T.trainExport(rows,preds).map(x=>({...x,schema:"datagoblin.proofcompactbench-decision-v2.1",prompt:packet(byId.get(x.id))}));
}
function report(rows,preds){return {...T.report(rows,preds),schema:"proofcompactbench-trace-score-v2.1"}}
function selfTest(){
 const old=T.selfTest();let checks=0;
 for(const r of library().generate(3,0x50434231,"train",false)){
  const before=T.packet(r),after=packet(r);
  if(after.trace_schema!==VERSION||before.trace_schema!=="proofcompactbench-decision-v2")throw Error("schema isolation");
  if(JSON.stringify(after.input)!==JSON.stringify(before.input))throw Error("input drift");
  if(["scheduling","repair"].includes(r.family)){
   if(!after.evidence_fields.includes("cumulative live weight")||!after.decision_task.includes("released immediately"))throw Error("missing convention");
  }else if(after.evidence_fields!==before.evidence_fields||after.decision_task!==before.decision_task)throw Error("unexpected change");
  checks++;
 }
 return {schema:"pcb-trace-receipt-v2.1",tests:old.tests+checks,status:"pass",frozen_v2_tests:old.tests,packet_isolation:checks};
}
export const T21={...T,packet,trainExport,report,selfTest};
