"use strict";
// RAManujan Bench v0.1: exact public development fixtures, witness checks, and Track 3 transfer qualification.
const fs = require("node:fs");
const path = require("node:path");

const DEFAULT_TRANSFER_REF_PATH = path.join(__dirname, "references", "stagecraft_c11_oracle_85.json");

function rng(seed) {
  let s = BigInt.asUintN(32, BigInt(seed)) || 1n;
  return n => { s ^= s << 13n; s = BigInt.asUintN(32,s); s ^= s >> 17n; s ^= s << 5n; s = BigInt.asUintN(32,s); return Number(s % BigInt(n)); };
}
function generate(seed=42, count=8) {
  if (!Number.isSafeInteger(seed)||!Number.isSafeInteger(count)||count<1||count>100) throw Error("bad seed/count");
  const draw=rng(seed), out=[];
  for(let i=0;i<count;i++){
    const L=2+draw(9), a=1+draw(4), b=1+draw(4), q=1+draw(4), n=L+6+draw(27);
    const id="jet-"+seed+"-"+i;
    out.push({id,family:"kdv_jet",root_id:id,params:{L,a,b,q,n},
      prompt:"Compute the exact signed integer coefficient of h^n in h^L(1-a*h)^2/(1+b*h)^q, as a formal power series over the rationals. Return {coefficient: decimal-string}. No modular-only answer."});
    const m=4, costs=Array.from({length:m},()=>1+draw(4)), caps=Array.from({length:m},()=>2+draw(4));
    const budget=6+draw(10), payout=Array.from({length:3},()=>Array.from({length:m},()=>draw(10)));
    const oid="alloc-"+seed+"-"+i;
    out.push({id:oid,family:"omega_robust_allocation",root_id:oid,params:{costs,caps,budget,payout},
      prompt:"Choose nonnegative integer counts x_i <= caps_i with total cost <= budget. Maximize min over the three rows of payout dot x. Return {counts:[...], worst: integer}. Any optimal witness is accepted."});
  }
  return out;
}
// Exact independent reference: repeated multiplication by the geometric series.
function jetOracle({L,a,b,q,n}) {
  if (![L,a,b,q,n].every(Number.isSafeInteger)||L<0||q<1||n<0||n>512||q>16||Math.abs(a)>16||Math.abs(b)>16) throw Error("invalid jet");
  const v=Array(n+1).fill(0n);
  if (L<=n) v[L]=1n;
  if (L+1<=n) v[L+1]=-2n*BigInt(a);
  if (L+2<=n) v[L+2]=BigInt(a)**2n;
  let x=v;
  const geom=[1n]; for(let i=1;i<=n;i++) geom.push(geom[i-1]*(-BigInt(b)));
  for(let j=0;j<q;j++){const y=Array(n+1).fill(0n);for(let i=0;i<=n;i++)for(let k=0;k<=i;k++)y[i]+=x[k]*geom[i-k];x=y;}
  return x[n];
}
// Separate closed-form cross-check (not the oracle implementation).
function binom(n,k){let v=1n;for(let i=1;i<=k;i++)v=v*BigInt(n-k+i)/BigInt(i);return v;}
function jetClosed({L,a,b,q,n}){
  let ans=0n;const c=[1n,-2n*BigInt(a),BigInt(a)**2n];
  for(let j=0;j<3;j++){let k=n-L-j;if(k>=0)ans+=c[j]*(-BigInt(b))**BigInt(k)*binom(q+k-1,q-1);}
  return ans;
}
function allocationOracle({costs,caps,budget,payout}){
  const n=costs.length;
  if(n<1||n>6||caps.length!==n||!Number.isSafeInteger(budget)||budget<0||budget>100||!costs.every(c=>Number.isSafeInteger(c)&&c>0)||!caps.every(c=>Number.isSafeInteger(c)&&c>=0&&c<=10)||payout.length<1||!payout.every(row=>row.length===n&&row.every(Number.isSafeInteger)))throw Error("invalid allocation");
  let best=-Infinity,witness=null;
  const dfs=(i,remaining,counts)=>{
    if(i===n){const value=Math.min(...payout.map(row=>row.reduce((v,p,j)=>v+p*counts[j],0)));if(value>best){best=value;witness=counts.slice();}return;}
    for(let k=0;k<=Math.min(caps[i],Math.floor(remaining/costs[i]));k++)dfs(i+1,remaining-k*costs[i],[...counts,k]);
  };dfs(0,budget,[]);
  return {worst:best,counts:witness};
}
function check(task,reply){
  if(!reply||typeof reply!=="object"||Array.isArray(reply))return {pass:false,reason:"invalid object"};
  if(task.family==="kdv_jet"){
    if(typeof reply.coefficient!=="string"||!/^[-]?(0|[1-9][0-9]*)$/.test(reply.coefficient)||reply.coefficient.length>4096)return {pass:false,reason:"invalid exact integer"};
    return {pass:BigInt(reply.coefficient)===jetOracle(task.params)};
  }
  if(task.family==="omega_robust_allocation"){
    const {costs,caps,budget,payout}=task.params, x=reply.counts;
    if(!Array.isArray(x)||x.length!==costs.length||!x.every((v,i)=>Number.isSafeInteger(v)&&v>=0&&v<=caps[i])||!Number.isSafeInteger(reply.worst))return {pass:false,reason:"invalid witness"};
    if(x.reduce((s,v,i)=>s+v*costs[i],0)>budget)return {pass:false,reason:"budget exceeded"};
    const w=Math.min(...payout.map(row=>row.reduce((s,p,i)=>s+p*x[i],0)));
    return {pass:w===reply.worst&&w===allocationOracle(task.params).worst};
  }
  return {pass:false,reason:"unknown family"};
}

// Track 3 implementation-transfer reference & incumbent ratchet qualification.
function loadTransferReference(refPath = DEFAULT_TRANSFER_REF_PATH) {
  return JSON.parse(fs.readFileSync(refPath, "utf8"));
}
function _posNum(v) { return typeof v === "number" && Number.isFinite(v) && v > 0; }
function _closeRatio(actual, expected, absTol = 0.06, relTol = 0.001) {
  return Math.abs(actual - expected) <= Math.max(absTol, Math.abs(expected) * relTol);
}

function validateTransferReference(ref) {
  const errs = [];
  if (!ref || typeof ref !== "object") return { ok: false, errors: ["invalid reference object"] };
  const pin = ref.source_pin || {};
  if (!/^[0-9a-f]{40}$/.test(pin.commit || "")) errs.push("invalid commit pin");
  for (const key of ["report", "receipt", "benchmark", "drop_in_wrapper", "c11_kernel", "pinned_engine_unmodified"]) {
    const f = pin.files && pin.files[key];
    if (!f || !/^[0-9a-f]{64}$/.test(f.sha256_lf || "")) errs.push(`missing/invalid sha256_lf for ${key}`);
  }
  const inv = ref.semantic_invariants || {};
  if (inv.stagecraft_engine_pinned_unmodified !== true) errs.push("pinned engine modified");
  if (inv.caller_dict_mutations !== 0) errs.push("caller dict mutated");
  if (inv.isolated_parity_matches !== inv.isolated_parity_total || inv.isolated_parity_total < 1) errs.push("isolated parity incomplete");
  if (inv.rlvr_verdict_matches !== inv.rlvr_verdict_total || inv.rlvr_verdict_total < 1) errs.push("rlvr parity incomplete");

  const raw = (ref.reference_measurements || {}).raw_ms || {};
  const q = (ref.reference_measurements || {}).qualifying_cold_and_e2e_speedups || {};
  const w = (ref.reference_measurements || {}).non_qualifying_warm_cache_diagnostics || {};
  const checks = [
    ["isolated_cold_vs_py_gac_mrv", raw.isolated_48_py_gac_mrv_ms / raw.isolated_48_c11_cold_ms, q.isolated_cold_vs_py_gac_mrv],
    ["isolated_cold_vs_py_scope_bt", raw.isolated_48_py_scope_bt_ms / raw.isolated_48_c11_cold_ms, q.isolated_cold_vs_py_scope_bt],
    ["rlvr_unsat_cold_vs_py_gac_mrv", raw.rlvr_unsat_96_py_gac_mrv_ms / raw.rlvr_unsat_96_c11_cold_ms, q.rlvr_unsat_cold_vs_py_gac_mrv],
    ["corpus_gen_e2e_vs_py_gac_mrv", raw.corpus_gen_40_unpatched_total_ms / raw.corpus_gen_40_c11_total_ms, q.corpus_gen_e2e_vs_py_gac_mrv],
    ["trajectory_pipeline_e2e_vs_py_gac_mrv", raw.trajectory_20_unpatched_total_ms / raw.trajectory_20_c11_total_ms, q.trajectory_pipeline_e2e_vs_py_gac_mrv],
    ["isolated_warm_vs_py_gac_mrv", raw.isolated_48_py_gac_mrv_ms / raw.isolated_48_c11_warm_ms, w.isolated_warm_vs_py_gac_mrv],
    ["isolated_warm_vs_py_scope_bt", raw.isolated_48_py_scope_bt_ms / raw.isolated_48_c11_warm_ms, w.isolated_warm_vs_py_scope_bt],
  ];
  for (const [name, calc, recorded] of checks) {
    if (!Number.isFinite(calc) || !Number.isFinite(recorded) || !_closeRatio(calc, recorded)) {
      errs.push(`ratio mismatch for ${name}: calc=${calc} recorded=${recorded}`);
    }
  }
  const ratchet = ref.baseline_ratchet || {};
  if (ratchet.active_incumbent_id !== "c11_scope_bt_85") errs.push("active_incumbent_id must be c11_scope_bt_85");
  if (!Array.isArray(ratchet.retired_baselines) || !ratchet.retired_baselines.includes("py_gac_mrv")) errs.push("py_gac_mrv must be retired");
  return { ok: errs.length === 0, errors: errs };
}

function qualifyTransfer(candidate, ref = loadTransferReference()) {
  const refCheck = validateTransferReference(ref);
  if (!refCheck.ok) return { qualified: false, reason: "invalid_reference", details: refCheck.errors };
  if (!candidate || typeof candidate !== "object" || Array.isArray(candidate)) {
    return { qualified: false, reason: "invalid_candidate" };
  }
  const ratchet = ref.baseline_ratchet;

  // 1. Exact correctness and preserved semantics MUST pass before speed is considered.
  const sem = candidate.semantics || {};
  const semFails = [];
  if (sem.stagecraft_engine_pinned_unmodified !== true) semFails.push("pinned_engine_modified");
  if (sem.exact_parity_pass !== true) semFails.push("exact_parity_failed");
  if (sem.trajectory_semantics_preserved !== true) semFails.push("trajectory_semantics_changed");
  if (sem.caller_dict_mutations !== 0) semFails.push("caller_dict_mutated");
  if (sem.sealed_confirm_reads !== 0) semFails.push("sealed_confirm_accessed");
  if (sem.cache_mutation_proof !== true) semFails.push("cache_not_mutation_proof");
  if (semFails.length > 0) return { qualified: false, reason: "semantics_or_parity_failed", details: semFails };

  // 2. Enforce baseline ratchet: future candidates MUST beat active incumbent (c11_scope_bt_85), never retired baselines.
  if (ratchet.retired_baselines.includes(candidate.baseline_id)) {
    return {
      qualified: false,
      reason: "retired_baseline_disqualified",
      details: [`Baseline '${candidate.baseline_id}' is retired; candidate must beat '${ratchet.active_incumbent_id}'.`],
    };
  }
  if (candidate.baseline_id !== ratchet.active_incumbent_id) {
    return {
      qualified: false,
      reason: "must_beat_active_incumbent",
      details: [`Expected baseline_id='${ratchet.active_incumbent_id}', got '${candidate.baseline_id}'.`],
    };
  }
  if (candidate.same_harness_matched !== true) {
    return { qualified: false, reason: "unmatched_harness" };
  }
  if (!Number.isSafeInteger(candidate.repeats) || candidate.repeats < ratchet.min_repeats) {
    return { qualified: false, reason: "insufficient_repeats", details: [`Need repeats >= ${ratchet.min_repeats}.`] };
  }

  // 3. Evaluate ONLY eligible cold and end-to-end metrics (warm-cache headlines are ignored/disqualified).
  const baseMs = candidate.baseline_ms || {};
  const candMs = candidate.candidate_ms || {};
  const primarySpeedups = {};
  const regressed = [];
  let maxPrimarySpeedup = 0;
  let bestMetric = null;

  for (const metric of ratchet.eligible_primary_metrics) {
    const b = baseMs[metric];
    const c = candMs[metric];
    if (b === undefined && c === undefined) continue;
    if (!_posNum(b) || !_posNum(c)) {
      return { qualified: false, reason: "invalid_timing", details: [`Invalid timing for ${metric}`] };
    }
    const ratio = Number((b / c).toFixed(4));
    primarySpeedups[metric] = ratio;
    if (ratio < ratchet.max_primary_regression_floor) regressed.push({ metric, ratio });
    if (ratio > maxPrimarySpeedup) {
      maxPrimarySpeedup = ratio;
      bestMetric = metric;
    }
  }

  if (Object.keys(primarySpeedups).length === 0) {
    return {
      qualified: false,
      reason: "no_eligible_cold_or_e2e_metrics",
      details: ["Warm-cache-only metrics cannot qualify; supply cold oracle and/or end-to-end timings."],
    };
  }
  if (regressed.length > 0) {
    return { qualified: false, reason: "primary_metric_regression", primary_speedups: primarySpeedups, regressed };
  }
  if (maxPrimarySpeedup < ratchet.min_improvement_ratio) {
    const warmOnly = (ratchet.disqualified_headline_metrics || []).some(
      m => _posNum(baseMs[m]) && _posNum(candMs[m]) && baseMs[m] / candMs[m] >= ratchet.min_improvement_ratio
    );
    return {
      qualified: false,
      reason: warmOnly ? "warm_cache_only_disqualified" : "below_min_improvement_threshold",
      min_required_ratio: ratchet.min_improvement_ratio,
      max_primary_speedup: maxPrimarySpeedup,
      primary_speedups: primarySpeedups,
    };
  }

  return {
    qualified: true,
    baseline_id: ratchet.active_incumbent_id,
    best_primary_metric: bestMetric,
    max_primary_speedup: maxPrimarySpeedup,
    primary_speedups: primarySpeedups,
  };
}

function selftest(){
  let cases=0; for(const task of generate(42,16).concat(generate(19,16))){
    if(task.family==="kdv_jet"){let a=jetOracle(task.params);if(a!==jetClosed(task.params)||!check(task,{coefficient:String(a)}).pass||check(task,{coefficient:String(a+1n)}).pass)throw Error("jet disagreement");}
    else {let r=allocationOracle(task.params);if(!check(task,r).pass||check(task,{counts:r.counts,worst:r.worst+1}).pass||check(task,{counts:Array(task.params.costs.length).fill(99),worst:r.worst}).pass)throw Error("allocation disagreement");}
    cases++;
  }
  const q={family:"omega_robust_allocation",params:{costs:[1,1],caps:[2,2],budget:2,payout:[[3,0],[0,4]]}};
  if(allocationOracle(q.params).worst!==3)throw Error("known allocation");

  // Track 3 reference & ratchet selftest
  const ref = loadTransferReference();
  const refVal = validateTransferReference(ref);
  if (!refVal.ok) throw Error("transfer reference invalid: " + refVal.errors.join("; "));

  const okSem = {
    stagecraft_engine_pinned_unmodified: true,
    exact_parity_pass: true,
    trajectory_semantics_preserved: true,
    caller_dict_mutations: 0,
    sealed_confirm_reads: 0,
    cache_mutation_proof: true,
  };
  const incMs = {
    isolated_cold_ms: ref.reference_measurements.raw_ms.isolated_48_c11_cold_ms,
    rlvr_unsat_cold_ms: ref.reference_measurements.raw_ms.rlvr_unsat_96_c11_cold_ms,
    corpus_e2e_ms: ref.reference_measurements.raw_ms.corpus_gen_40_c11_total_ms,
    trajectory_e2e_ms: ref.reference_measurements.raw_ms.trajectory_20_c11_total_ms,
    isolated_warm_ms: ref.reference_measurements.raw_ms.isolated_48_c11_warm_ms,
  };
  // Reject retired GAC+MRV baseline gaming
  const rRetired = qualifyTransfer({
    baseline_id: "py_gac_mrv", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: { isolated_cold_ms: 1239.956 }, candidate_ms: { isolated_cold_ms: 8.45 },
  }, ref);
  if (rRetired.qualified || rRetired.reason !== "retired_baseline_disqualified") throw Error("failed retired baseline rejection");
  // Reject warm-cache-only gaming
  const rWarm = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_warm_ms: incMs.isolated_warm_ms / 5 },
  }, ref);
  if (rWarm.qualified || rWarm.reason !== "warm_cache_only_disqualified") throw Error("failed warm-cache rejection");
  // Reject parity/semantics violation even with 2x cold gain
  const rBadSem = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3,
    semantics: { ...okSem, exact_parity_pass: false },
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_cold_ms: incMs.isolated_cold_ms / 2 },
  }, ref);
  if (rBadSem.qualified || rBadSem.reason !== "semantics_or_parity_failed") throw Error("failed parity rejection");
  // Reject sub-10% noise
  const rSmall = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_cold_ms: incMs.isolated_cold_ms / 1.04 },
  }, ref);
  if (rSmall.qualified || rSmall.reason !== "below_min_improvement_threshold") throw Error("failed threshold rejection");
  // Accept genuine >=10% cold gain over c11_scope_bt_85 with preserved semantics & non-regression
  const rGood = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_cold_ms: incMs.isolated_cold_ms / 1.25 },
  }, ref);
  if (!rGood.qualified || rGood.best_primary_metric !== "isolated_cold_ms") throw Error("failed genuine candidate acceptance");

  return {
    cases,
    known_allocation: true,
    wrong_answer_checks: true,
    public_dev_only: true,
    transfer_reference_id: ref.reference_id,
    transfer_incumbent_id: ref.baseline_ratchet.active_incumbent_id,
    transfer_ratchet_checks: true,
  };
}
const api={generate,check,selftest,jetOracle,jetClosed,allocationOracle,loadTransferReference,validateTransferReference,qualifyTransfer};
if(typeof module!=="undefined")module.exports=api;
if(typeof require!=="undefined"&&typeof module!=="undefined"&&require.main===module){
  const [cmd,a,b]=process.argv.slice(2);
  if(cmd==="selftest")console.log(JSON.stringify(selftest()));
  else if(cmd==="generate")console.log(JSON.stringify(generate(Number(a||42),Number(b||8)),null,2));
  else if(cmd==="verify"){
    const tasks=JSON.parse(fs.readFileSync(a,"utf8")), replies=JSON.parse(fs.readFileSync(b,"utf8"));
    const rows=tasks.map(t=>({id:t.id,family:t.family,...check(t,replies[t.id])}));
    console.log(JSON.stringify({total:rows.length,passed:rows.filter(r=>r.pass).length,rows},null,2));
  } else if(cmd==="qualify-transfer"){
    const cand=JSON.parse(fs.readFileSync(a,"utf8"));
    const ref=loadTransferReference(b||DEFAULT_TRANSFER_REF_PATH);
    const res=qualifyTransfer(cand,ref);
    console.log(JSON.stringify(res,null,2));
    if(!res.qualified)process.exitCode=1;
  } else {
    console.error("usage: node ramanujan.cjs selftest | generate SEED COUNT | verify TASKS.json REPLIES.json | qualify-transfer CANDIDATE.json [REF.json]");
    process.exitCode=2;
  }
}
