import fs from "node:fs";
import {createHash} from "node:crypto";
import {T} from "./trace_core.mjs";
const [mode,input,preds,out]=process.argv.slice(2);
const read=f=>fs.readFileSync(f,"utf8").split(/\r?\n/).filter(Boolean).map(JSON.parse);
const write=(f,rows)=>fs.writeFileSync(f,rows.map(r=>JSON.stringify(r)).join("\n")+"\n",{flag:"wx"});
const hash=f=>createHash("sha256").update(fs.readFileSync(f)).digest("hex");
if(mode==="self-test")console.log(JSON.stringify(T.selfTest(),null,2));
else if(mode==="packets"){if(!input||!preds)throw Error("packets GOLD.jsonl TRACE.public.jsonl");write(preds,read(input).map(T.packet))}
else if(mode==="grade"){if(!input||!preds||!out)throw Error("grade GOLD PRED OUT");const g=T.report(read(input),read(preds));fs.writeFileSync(out,JSON.stringify({...g,gold_sha256:hash(input),predictions_sha256:hash(preds)},null,2)+"\n",{flag:"wx"});const {details,...summary}=g;console.log(JSON.stringify(summary,null,2))}
else if(mode==="export-train"){if(!input||!preds||!out)throw Error("export-train GOLD PRED OUT");write(out,T.trainExport(read(input),read(preds)))}
else throw Error("self-test | packets GOLD PUBLIC | grade GOLD PRED OUT | export-train GOLD PRED OUT");
