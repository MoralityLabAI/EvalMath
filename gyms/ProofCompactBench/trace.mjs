import fs from "node:fs";
import path from "node:path";
import {createHash} from "node:crypto";
import {T as T2} from "./trace_core.mjs";
import {T21} from "./trace_v21_core.mjs";
const traceVersion=process.env.PCB_TRACE_VERSION??"v2";
if(!["v2","v2.1"].includes(traceVersion))throw Error("invalid PCB_TRACE_VERSION");
const T=traceVersion==="v2.1"?T21:T2;
const [mode,input,preds,out,extra]=process.argv.slice(2);
const read=f=>fs.readFileSync(f,"utf8").split(/\r?\n/).filter(Boolean).map(JSON.parse);
const write=(f,rows)=>fs.writeFileSync(f,rows.map(r=>JSON.stringify(r)).join("\n")+"\n",{flag:"wx"});
const hash=f=>createHash("sha256").update(fs.readFileSync(f)).digest("hex");
if(mode==="self-test")console.log(JSON.stringify(T.selfTest(),null,2));
else if(mode==="packets"){if(!input||!preds)throw Error("packets GOLD.jsonl TRACE.public.jsonl");write(preds,read(input).map(T.packet))}
else if(mode==="grade"){if(!input||!preds||!out)throw Error("grade GOLD PRED OUT");const g=T.report(read(input),read(preds));fs.writeFileSync(out,JSON.stringify({...g,gold_sha256:hash(input),predictions_sha256:hash(preds)},null,2)+"\n",{flag:"wx"});const {details,...summary}=g;console.log(JSON.stringify(summary,null,2))}
else if(mode==="export-train"){if(!input||!preds||!out)throw Error("export-train GOLD PRED OUT");write(out,T.trainExport(read(input),read(preds)))}
else if(mode==="export-fable"){
 // GOLD, exact PUBLIC packet file, API run directory, and new output file.
 if(!input||!preds||!out||!extra)throw Error("export-fable GOLD PUBLIC RUN_DIR OUT");
 const rows=read(input),packets=read(preds),run=out;
 const m=JSON.parse(fs.readFileSync(path.join(run,"manifest.json"),"utf8"));
 const ledger=read(path.join(run,"ledger.jsonl")),visible=read(path.join(run,"visible_responses.jsonl")),answers=read(path.join(run,"predictions.jsonl"));
 const require=(x,s)=>{if(!x)throw Error(s)};
 require(m.schema==="pcb-fable-api-v1"&&m.mode==="run"&&m.packets_sha256===hash(preds)&&["claude-fable-5-2","claude-fable-5-1"].includes(m.model),"run manifest mismatch");
 const byGold=new Map(rows.map(r=>[r.id,r])),byPacket=new Map(packets.map(r=>[r.id,r]));
 require(byGold.size===rows.length&&byPacket.size===packets.length&&Array.isArray(m.selected_ids)&&new Set(m.selected_ids).size===m.selected_ids.length,"duplicate input");
 const select=new Set(m.selected_ids),byResponse=new Map(),byReserve=new Map(),byVisible=new Map();
 const unique=(map,r)=>{require(select.has(r.id)&&!map.has(r.id),"duplicate or unknown run event");map.set(r.id,r)};
 for(const r of ledger){if(r.event==="response")unique(byResponse,r);if(r.event==="reserved")unique(byReserve,r)}
 for(const r of visible)unique(byVisible,r);
 for(const a of answers){
  const p=byPacket.get(a.id),g=byGold.get(a.id),r=byResponse.get(a.id),v=byVisible.get(a.id),q=byReserve.get(a.id);
  require(select.has(a.id)&&p&&g&&JSON.stringify(p)===JSON.stringify(T.packet(g)),"packet/gold mismatch");
  require(r&&v&&q&&r.model===m.model&&v.model===m.model&&r.response_id===v.response_id&&r.stop_reason==="end_turn"&&v.stop_reason==="end_turn","unmatched provider response");
  require(createHash("sha256").update(v.text).digest("hex")===r.visible_text_sha256&&JSON.stringify(JSON.parse(v.text))===JSON.stringify(a),"response text mismatch");
 }
 const candidates=T.trainExport(rows,answers).map(x=>{
  const r=byResponse.get(x.id),q=byReserve.get(x.id);
  return {...x,teacher:{provider:"anthropic",model:m.model,effort:m.effort,response_id:r.response_id,usage:r.usage,estimated_cost_usd:r.estimated_cost_usd,request_sha256:q.request_sha256,visible_text_sha256:r.visible_text_sha256,packets_sha256:m.packets_sha256,system_sha256:m.system_sha256,ledger_sha256:hash(path.join(run,"ledger.jsonl"))},provenance_status:"local API ledger consistency checked; not a provider-signed receipt"};
 });
 write(extra,candidates);console.log(JSON.stringify({schema:"pcb-fable-export-receipt-v1",candidates:candidates.length,training_ready:false,admitted_tokens:0},null,2));
}
else throw Error("self-test | packets GOLD PUBLIC | grade GOLD PRED OUT | export-train GOLD PRED OUT | export-fable GOLD PUBLIC RUN_DIR OUT");
