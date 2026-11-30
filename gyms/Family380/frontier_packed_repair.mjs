// EXTREMAL-21 trusted packed repair, clean raw rows + exact dirty subset.
export const packedRepair380=function packedRepair380(G,K,P){
 const ck=(v,m)=>{if(!v)throw Error("repair: "+m)};
 function repair(N,R,history,focus,payload,{cap=Infinity,nodeCap=3000,recordCap=10000,numberPath=true}={}){
  R=BigInt(R);
  let view=null,prior=null,graph,parts=[],oldHistory=[],sameScope=false,extra={repair_open_bytes:0,repair_open_ints:0,repair_prefix_checks:0,repair_materializations:0,repair_read_bytes:0,repair_read_ints:0,repair_suffix_slot_tests:0,repair_clean_anchors:0,repair_dirty_anchors:0,repair_clean_records:0,repair_stale_records:0,repair_seed_validation_checks:0,repair_cold_scope:0};
  if(payload!==null){
   view=P.open(payload,history,{numberPath});ck(view.N===N&&view.R===R&&view.status==="complete","prior domain/completeness");
   sameScope=focus===null?view.focus===null:view.focus!==null&&view.matches(focus);
   oldHistory=view.historyRows();
   extra.repair_open_bytes=view.stats.open_bytes;extra.repair_open_ints=view.stats.open_ints;extra.repair_prefix_checks=view.stats.prefix_checks;
  }
  if(view&&sameScope){
   prior=view.repairPlan(focus);
   graph=G.anchorFrontier(N,R,history,{focus,nodeCap,recordCap,subsetPlan:prior.subsetPlan});
   ck(["subset_complete","subset_unknown"].includes(graph.status),"subset status");
   parts=prior.cleanRows.concat(graph.records.map(r=>({slot:r.slot,record:r,raw:prior.seedSpans.get(r)??null}))).sort((a,b)=>a.slot-b.slot);
   extra.repair_clean_anchors=prior.stats.clean_anchors;extra.repair_dirty_anchors=prior.stats.dirty_anchors;extra.repair_clean_records=prior.cleanRows.length;extra.repair_stale_records=prior.stats.stale_records;
   for(let k of ["repair_materializations","repair_read_bytes","repair_read_ints","repair_suffix_slot_tests"])extra[k]=prior.stats[k];
   extra.repair_seed_validation_checks=graph.stats.seed_validation_checks??0;
   // Match the original graph accounting: suffix validation moved to
   // packed scan, while all dirty graph operations retain their counts.
   graph.stats.suffix_checks=prior.stats.suffix_checks;
  }else{
   graph=G.anchorFrontier(N,R,history,{focus,nodeCap,recordCap});
   parts=graph.records.map(r=>({slot:r.slot,record:r}));
   if(view)extra.repair_cold_scope++;
  }
  const complete=graph.status==="complete"||graph.status==="subset_complete",status=complete?"complete":"unknown";
  const header={status,N,R,focus:focus===null?null:focus.slice(),history:graph.history,records:[]};
  const encoded=K.encodeParts(header,parts,oldHistory,{cap:complete?cap:0});
  return {status,reason:graph.reason,admitted:complete&&encoded.payload!==null,length:encoded.length,payload:encoded.payload,stats:graph.stats,codec:encoded.stats,extra,sameScope,priorHistoryLength:view?.historyLength??0,recordCount:parts.length};
 }
 return {repair}
};
