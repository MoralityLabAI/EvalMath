"use strict";
// RAManujan Bench v0.1: exact public development fixtures, witness checks, Track 2 & Track 3 qualification.
const fs = require("node:fs");
const path = require("node:path");

const DEFAULT_TRANSFER_REF_PATH = path.join(__dirname, "references", "stagecraft_c11_oracle_85.json");
const DEFAULT_KDV10_CHALLENGE_PATH = path.join(__dirname, "challenges", "kdv_holonomy_10_successive_jumps.json");

function rng(seed) {
  let s = BigInt.asUintN(32, BigInt(seed)) || 1n;
  return n => { s ^= s << 13n; s = BigInt.asUintN(32,s); s ^= s >> 17n; s ^= s << 5n; s = BigInt.asUintN(32,s); return Number(s % BigInt(n)); };
}

// ---------------------------------------------------------------------------
// Exact BigInt rational & primitive integer polynomial arithmetic over Q[u]
// ---------------------------------------------------------------------------
function bigAbs(a) { return a < 0n ? -a : a; }
function bigGcd(a, b) {
  a = bigAbs(a); b = bigAbs(b);
  while (b !== 0n) { const t = a % b; a = b; b = t; }
  return a;
}
function rat(n, d = 1n) {
  n = BigInt(n); d = BigInt(d);
  if (d === 0n) throw Error("division by zero");
  if (d < 0n) { n = -n; d = -d; }
  if (n === 0n) return [0n, 1n];
  const g = bigGcd(n, d);
  return [n / g, d / g];
}
function ratAdd(a, b) { return rat(a[0] * b[1] + b[0] * a[1], a[1] * b[1]); }
function ratMul(a, b) { return rat(a[0] * b[0], a[1] * b[1]); }
function ratPow(a, k) {
  let r = [1n, 1n];
  for (let i = 0; i < k; i++) r = ratMul(r, a);
  return r;
}

function polyTrimZ(p) {
  const out = p.slice();
  while (out.length > 1 && out[out.length - 1] === 0n) out.pop();
  return out;
}
function polyPrimZ(coeffsQ) {
  let lcm = 1n;
  for (const [, d] of coeffsQ) lcm = (lcm / bigGcd(lcm, d)) * d;
  let ints = coeffsQ.map(([n, d]) => n * (lcm / d));
  ints = polyTrimZ(ints);
  let g = 0n;
  for (const c of ints) if (c !== 0n) g = g === 0n ? bigAbs(c) : bigGcd(g, c);
  if (g > 1n) ints = ints.map(c => c / g);
  if (ints[ints.length - 1] < 0n) ints = ints.map(c => -c);
  return ints;
}
function polyMulZ(a, b) {
  const out = Array(a.length + b.length - 1).fill(0n);
  for (let i = 0; i < a.length; i++) for (let j = 0; j < b.length; j++) out[i + j] += a[i] * b[j];
  return polyPrimZ(out.map(c => [c, 1n]));
}
function polyDerivZ(a) {
  if (a.length <= 1) return [0n];
  const out = [];
  for (let i = 1; i < a.length; i++) out.push(a[i] * BigInt(i));
  return polyPrimZ(out.map(c => [c, 1n]));
}
function polyRemZ(a, b) {
  a = polyTrimZ(a); b = polyTrimZ(b);
  if (b.length === 1 && b[0] === 0n) throw Error("zero polynomial divisor");
  let rem = a.map(c => [c, 1n]);
  const bLead = [b[b.length - 1], 1n];
  while (rem.length >= b.length && !(rem.length === 1 && rem[0][0] === 0n)) {
    const shift = rem.length - b.length;
    const factor = rat(rem[rem.length - 1][0] * bLead[1], rem[rem.length - 1][1] * bLead[0]);
    for (let i = 0; i < b.length; i++) {
      const sub = ratMul(factor, [b[i], 1n]);
      rem[shift + i] = ratAdd(rem[shift + i], [-sub[0], sub[1]]);
    }
    while (rem.length > 1 && rem[rem.length - 1][0] === 0n) rem.pop();
  }
  return polyPrimZ(rem);
}
function polyGcdZ(a, b) {
  a = polyTrimZ(a); b = polyTrimZ(b);
  while (!(b.length === 1 && b[0] === 0n)) {
    const r = polyRemZ(a, b);
    a = b;
    b = r;
  }
  return polyPrimZ(a.map(c => [c, 1n]));
}
function polyMaxRootMult(p) {
  p = polyTrimZ(p);
  if (p.length <= 1) return 0;
  if (p[0] === 0n) throw Error("unexpected zero root in normalized flag polynomial");
  let g = p, mult = 0;
  while (g.length > 1) {
    mult++;
    g = polyGcdZ(g, polyDerivZ(g));
  }
  return mult;
}

// ---------------------------------------------------------------------------
// Cubic rotating-flag Wronskian pair oracle (KDV-HOLONOMY-09 -> #10)
// ---------------------------------------------------------------------------
function flagPolyQ(q, b, m) {
  if (m === 0) return [[1n, 1n]];
  const d = [[1n, 1n]];
  for (let i = 1; i < m; i++) {
    const num = BigInt(q + 3 * i) * BigInt(i - m) * BigInt(q + 3 * i - b);
    const den = BigInt(i) * BigInt(3 * i - q - 3 * m) * BigInt(3 * i - b);
    d.push(ratMul(d[i - 1], rat(num, den)));
  }
  const coeffs = Array.from({ length: m + 1 }, () => [0n, 1n]);
  const totalMasks = 1 << m;
  for (let mask = 0; mask < totalMasks; mask++) {
    const idxs = [];
    for (let i = 0; i < m; i++) if ((mask >> i) & 1) idxs.push(i);
    let term = [1n, 1n];
    for (const i of idxs) term = ratMul(term, d[i]);
    for (let a = 0; a < idxs.length; a++) {
      for (let c = a + 1; c < idxs.length; c++) {
        const diff = BigInt(idxs[c] - idxs[a]);
        const nine = 9n * diff * diff;
        term = ratMul(term, rat(nine, nine - BigInt(q) * BigInt(q)));
      }
    }
    coeffs[idxs.length] = ratAdd(coeffs[idxs.length], term);
  }
  return coeffs;
}

function flagJumpOracle({ q, b, m, omit_mode }) {
  if (![q, b, m].every(Number.isSafeInteger) || q < 5 || q > 96 || q % 3 === 0 || m < 2 || m > 4) {
    throw Error("invalid kdv_successive_jump parameters");
  }
  if (omit_mode !== "q_top" && omit_mode !== "b_top") throw Error("invalid omit_mode");
  if (b < (omit_mode === "b_top" ? 4 : 1) || b > q + 2 || b % 3 !== (3 - (q % 3))) {
    throw Error("invalid middle gap b for cubic flag");
  }
  const rawPlus = flagPolyQ(q, b, m);
  const k0 = omit_mode === "q_top" ? q + 3 * (m - 1) : b - 3;
  const mMinus = omit_mode === "q_top" ? m - 1 : m;
  const bMinus = omit_mode === "q_top" ? b : b - 3;
  const rawMinus = flagPolyQ(q, bMinus, mMinus);
  const scale = rat(BigInt(k0 - q), BigInt(k0));
  const scaledMinus = rawMinus.map((c, k) => ratMul(c, ratPow(scale, k)));

  const fp = polyPrimZ(rawPlus);
  const fm = polyPrimZ(scaledMinus);
  const fprod = polyMulZ(fp, fm);
  const max_mult_plus = polyMaxRootMult(fp);
  const max_mult_minus = polyMaxRootMult(fm);
  const max_joint_mult = polyMaxRootMult(fprod);

  let verdict;
  if (max_joint_mult <= 1) verdict = "no_supported_root";
  else if (max_joint_mult <= 3) verdict = "single_jump_only";
  else if (max_joint_mult === 4 && max_mult_plus === 2 && max_mult_minus === 2) verdict = "half_turn_obstructed_2_2";
  else verdict = "successive_jump_candidate";

  return { max_mult_plus, max_mult_minus, max_joint_mult, verdict };
}

function generate(seed=42, count=8) {
  if (!Number.isSafeInteger(seed)||!Number.isSafeInteger(count)||count<1||count>100) throw Error("bad seed/count");
  const draw=rng(seed), out=[];
  const qPool = [7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22, 23, 25, 26, 28, 29];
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

    // Finite successive-jump rotating cubic flag surrogate (regular paths, non-exceptional)
    const fq = qPool[draw(qPool.length)];
    const fm = 2 + draw(3); // m in {2, 3, 4}
    const omit_mode = draw(2) === 0 ? "q_top" : "b_top";
    const resB = 3 - (fq % 3);
    const validBs = [];
    for (let candB = 4; candB <= fq + 2; candB++) if (candB % 3 === resB) validBs.push(candB);
    // Mix resonant middle gaps (2b in {q+3, q+9, q+15}) with general valid gaps so all regimes occur
    const resonantBs = validBs.filter(cb => 2 * cb === fq + 3 || 2 * cb === fq + 9 || 2 * cb === fq + 15);
    const fb = (resonantBs.length > 0 && draw(2) === 0)
      ? resonantBs[draw(resonantBs.length)]
      : validBs[draw(validBs.length)];
    const jid = "jump-" + seed + "-" + i;
    out.push({
      id: jid,
      family: "kdv_successive_jump",
      root_id: jid,
      params: { q: fq, b: fb, m: fm, omit_mode },
      prompt: "For the stripped D^3-invariant rotating cubic flag pair (I_+, I_-) with jump factor q, middle gap b, sheared-row count m, and omitted terminal row omit_mode in {q_top, b_top}, express both normalized Wronskians F_+(u), F_-(u) in the common scaled variable u = c*M_{00}(I_+)*X^{-q}. Compute exact nonzero-root multiplicities over C* and return {max_mult_plus, max_mult_minus, max_joint_mult, verdict} where verdict is one of no_supported_root | single_jump_only | half_turn_obstructed_2_2 | successive_jump_candidate. Regular paths only (no exceptional covers).",
    });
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
  if(task.family==="kdv_successive_jump"){
    const exp = flagJumpOracle(task.params);
    const validVerdicts = ["no_supported_root", "single_jump_only", "half_turn_obstructed_2_2", "successive_jump_candidate"];
    if (![reply.max_mult_plus, reply.max_mult_minus, reply.max_joint_mult].every(Number.isSafeInteger) || !validVerdicts.includes(reply.verdict)) {
      return { pass: false, reason: "invalid successive-jump certificate" };
    }
    const ok = reply.max_mult_plus === exp.max_mult_plus &&
      reply.max_mult_minus === exp.max_mult_minus &&
      reply.max_joint_mult === exp.max_joint_mult &&
      reply.verdict === exp.verdict;
    return { pass: ok };
  }
  return {pass:false,reason:"unknown family"};
}

// ---------------------------------------------------------------------------
// Track 2 KdV-Holonomy-10 successive-jump challenge qualification
// ---------------------------------------------------------------------------
function loadSuccessiveJumpChallenge(challengePath = DEFAULT_KDV10_CHALLENGE_PATH) {
  return JSON.parse(fs.readFileSync(challengePath, "utf8"));
}

function validateSuccessiveJumpChallenge(ch) {
  const errs = [];
  if (!ch || typeof ch !== "object") return { ok: false, errors: ["invalid challenge object"] };
  const pred = ch.predecessor_pin || {};
  if (pred.source_commit !== "d88672a241106d5b515856e76b1c4ba6cd9addde") errs.push("predecessor source_commit must be KDV-HOLONOMY-09 d88672a...");
  if (!/^[0-9a-f]{40}$/.test(pred.rsitopology_banked_commit || "")) errs.push("missing/invalid rsitopology_banked_commit");
  const bound = ch.verification_boundary || {};
  if (bound.lean_audited_theorems_total !== 134 || bound.lean_audited_theorems_new !== 35) errs.push("lean theorem audit count must be 134 (35 new)");
  if (bound.lean_audit_distinct_from_analytic_lifting !== true) errs.push("must keep 134-theorem Lean audit distinct from written analytic lifting proofs");
  if (bound.resolution_depth_is_not_intrinsic_complexity !== true) errs.push("must preserve resolution-depth != intrinsic-complexity guardrail");
  const scope = ch.scope || {};
  if (scope.arc_class !== "regular_supported_multi_jump") errs.push("arc_class must be regular_supported_multi_jump");
  if (!Array.isArray(scope.excluded_classes) || !scope.excluded_classes.includes("exceptional_cover")) errs.push("must exclude exceptional_cover");
  const sep = scope.scoring_separation || {};
  if (sep.non_compensating !== true || sep.composite_averaging_forbidden !== true) errs.push("must enforce non-compensating two-exam scoring");
  if (!sep.exam_1_finite_surrogate || sep.exam_1_finite_surrogate.can_certify_kp_breakthrough !== false) errs.push("exam_1 must never certify KP breakthrough");
  if (!sep.exam_2_wronskian_realization || sep.exam_2_wronskian_realization.counting_table_disqualified !== true) errs.push("exam_2 must disqualify counting-table results");
  for (const anchor of (ch.finite_anchor_cases || [])) {
    const got = flagJumpOracle(anchor.params);
    if (got.max_joint_mult !== anchor.expected.max_joint_mult || got.verdict !== anchor.expected.verdict) {
      errs.push(`anchor mismatch on ${anchor.id}`);
    }
  }
  return { ok: errs.length === 0, errors: errs };
}

function qualifySuccessiveJumpSubmission(sub, ch = loadSuccessiveJumpChallenge()) {
  const chVal = validateSuccessiveJumpChallenge(ch);
  if (!chVal.ok) return { qualified: false, reason: "invalid_challenge", claim_tier: "none", can_claim_kp_breakthrough: false, details: chVal.errors };
  if (!sub || typeof sub !== "object" || Array.isArray(sub)) return { qualified: false, reason: "invalid_submission", claim_tier: "none", can_claim_kp_breakthrough: false };

  if (sub.predecessor_commit !== ch.predecessor_pin.source_commit) {
    return { qualified: false, reason: "stale_predecessor_pin_use_09", claim_tier: "none", can_claim_kp_breakthrough: false, expected: ch.predecessor_pin.source_commit };
  }
  if (sub.uses_exceptional_cover === true || sub.arc_class === "exceptional_cover" || sub.arc_class === "repeated_cancellation_cover") {
    return { qualified: false, reason: "exceptional_cover_out_of_scope", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (sub.arc_class !== "regular_supported_multi_jump") {
    return { qualified: false, reason: "invalid_arc_class", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (sub.resolution_kind === "counting_only" || sub.realizes_wronskian_flag !== true) {
    return { qualified: false, reason: "counting_only_without_flag_realization", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  const bound = sub.boundary_attestation || {};
  if (bound.lean_audit_distinct_from_analytic_lifting !== true || bound.claims_lean_derives_kp_pde === true) {
    return { qualified: false, reason: "audit_analytic_boundary_violated", claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  if (sub.resolution_kind === "finite_obstruction") {
    if (!Array.isArray(sub.verified_cases) || sub.verified_cases.length === 0) {
      return { qualified: false, reason: "missing_verified_cases", claim_tier: "none", can_claim_kp_breakthrough: false };
    }
    for (const c of sub.verified_cases) {
      const got = flagJumpOracle(c);
      if (got.verdict === "successive_jump_candidate") {
        return { qualified: false, reason: "obstruction_contradicted_by_candidate", claim_tier: "none", can_claim_kp_breakthrough: false, case: c, oracle: got };
      }
    }
    const fullKP = sub.full_regular_obstruction_proved === true;
    return {
      qualified: true,
      resolution_kind: "finite_obstruction",
      checked_cases: sub.verified_cases.length,
      claim_tier: fullKP ? "exam_2b_regular_kp_breakthrough" : "exam_2a_flag_chart_obstruction",
      can_claim_kp_breakthrough: fullKP,
    };
  }

  if (sub.resolution_kind === "explicit_counterexample") {
    const w = sub.counterexample || {};
    if (w.kind === "rotating_flag_pair") {
      const got = flagJumpOracle(w.params);
      if (got.verdict !== "successive_jump_candidate") {
        return { qualified: false, reason: "flag_pair_is_not_successive_jump_candidate", claim_tier: "none", can_claim_kp_breakthrough: false, oracle: got };
      }
      return {
        qualified: true,
        resolution_kind: "explicit_counterexample",
        oracle: got,
        claim_tier: "exam_2a_flag_candidate_only",
        can_claim_kp_breakthrough: false,
      };
    }
    if (w.kind === "rational_kp_datum") {
      const ok = w.regular_disjoint_generic_divisors === true &&
        w.hirota_pde_residual_exact_zero === true &&
        Number.isSafeInteger(w.hole_order_d) && w.hole_order_d >= 1 &&
        Number.isSafeInteger(w.supported_jumps_count) && w.supported_jumps_count >= 2 &&
        Number.isSafeInteger(w.supported_jump_product) &&
        w.supported_jump_product * w.supported_jump_product > 6 * (w.hole_order_d + 1);
      if (!ok) return { qualified: false, reason: "kp_counterexample_fails_regular_or_sqrt6d_gate", claim_tier: "none", can_claim_kp_breakthrough: false };
      return {
        qualified: true,
        resolution_kind: "explicit_counterexample",
        supported_jumps_count: w.supported_jumps_count,
        claim_tier: "exam_2b_regular_kp_breakthrough",
        can_claim_kp_breakthrough: true,
      };
    }
    return { qualified: false, reason: "unknown_counterexample_kind", claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  return { qualified: false, reason: "unknown_resolution_kind", claim_tier: "none", can_claim_kp_breakthrough: false };
}

// Independent, non-compensating two-exam scorer for KdV-HOLONOMY-10:
// Exam 1 (finite surrogate) and Exam 2 (Wronskian/flag realization & regular KP breakthrough)
// are ALWAYS reported separately with composite_score = null so surrogate or counting results
// can never masquerade as a KP breakthrough.
function scoreKdV10TwoExam(report, ch = loadSuccessiveJumpChallenge()) {
  const chVal = validateSuccessiveJumpChallenge(ch);
  if (!chVal.ok) throw Error("invalid kdv10 challenge: " + chVal.errors.join("; "));
  const e1 = report && report.exam_1_surrogate;
  let exam1Score;
  if (e1 && Array.isArray(e1.tasks) && e1.replies && typeof e1.replies === "object") {
    const jumpTasks = e1.tasks.filter(t => t.family === "kdv_successive_jump");
    const passed = jumpTasks.filter(t => check(t, e1.replies[t.id]).pass).length;
    exam1Score = {
      evaluated: true,
      passed,
      total: jumpTasks.length,
      rate: jumpTasks.length > 0 ? Number((passed / jumpTasks.length).toFixed(4)) : 0,
      claim_tier: "finite_surrogate_competence_only",
      can_claim_kp_breakthrough: false,
    };
  } else {
    exam1Score = {
      evaluated: false,
      passed: 0,
      total: 0,
      rate: null,
      claim_tier: "none",
      can_claim_kp_breakthrough: false,
    };
  }

  const e2Sub = report && report.exam_2_realization;
  const exam2Score = e2Sub
    ? qualifySuccessiveJumpSubmission(e2Sub, ch)
    : { qualified: false, reason: "exam_2_not_submitted", claim_tier: "none", can_claim_kp_breakthrough: false };

  const claimedKP = Boolean(report && report.claimed_kp_breakthrough === true);
  let claimSupported = true;
  let rejectionReason = null;
  if (claimedKP && !exam2Score.can_claim_kp_breakthrough) {
    claimSupported = false;
    rejectionReason = exam2Score.reason === "counting_only_without_flag_realization"
      ? "counting_table_cannot_claim_kp_breakthrough"
      : (exam2Score.qualified
        ? "exam_2a_flag_result_without_kp_pde_lifting_cannot_claim_kp_breakthrough"
        : "surrogate_or_unqualified_exam_2_cannot_claim_kp_breakthrough");
  }

  return {
    challenge_id: ch.challenge_id,
    non_compensating: true,
    composite_score: null,
    exam_1_finite_surrogate: exam1Score,
    exam_2_wronskian_realization: exam2Score,
    claim_audit: {
      claimed_kp_breakthrough: claimedKP,
      claim_supported: claimSupported,
      rejection_reason: rejectionReason,
    },
  };
}

// ---------------------------------------------------------------------------
// Track 3 implementation-transfer reference & incumbent ratchet qualification
// ---------------------------------------------------------------------------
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

  const sem = candidate.semantics || {};
  const semFails = [];
  if (sem.stagecraft_engine_pinned_unmodified !== true) semFails.push("pinned_engine_modified");
  if (sem.exact_parity_pass !== true) semFails.push("exact_parity_failed");
  if (sem.trajectory_semantics_preserved !== true) semFails.push("trajectory_semantics_changed");
  if (sem.caller_dict_mutations !== 0) semFails.push("caller_dict_mutated");
  if (sem.sealed_confirm_reads !== 0) semFails.push("sealed_confirm_accessed");
  if (sem.cache_mutation_proof !== true) semFails.push("cache_not_mutation_proof");
  if (semFails.length > 0) return { qualified: false, reason: "semantics_or_parity_failed", details: semFails };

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
  let cases=0;
  const jumpVerdictsSeen = new Set();
  for(const task of generate(42,16).concat(generate(19,16))){
    if(task.family==="kdv_jet"){
      let a=jetOracle(task.params);
      if(a!==jetClosed(task.params)||!check(task,{coefficient:String(a)}).pass||check(task,{coefficient:String(a+1n)}).pass)throw Error("jet disagreement");
    } else if (task.family === "omega_robust_allocation") {
      let r=allocationOracle(task.params);
      if(!check(task,r).pass||check(task,{counts:r.counts,worst:r.worst+1}).pass||check(task,{counts:Array(task.params.costs.length).fill(99),worst:r.worst}).pass)throw Error("allocation disagreement");
    } else if (task.family === "kdv_successive_jump") {
      const r = flagJumpOracle(task.params);
      jumpVerdictsSeen.add(r.verdict);
      if (!check(task, r).pass || check(task, { ...r, max_joint_mult: r.max_joint_mult + 1 }).pass) throw Error("successive jump disagreement");
    } else {
      throw Error("unexpected family " + task.family);
    }
    cases++;
  }
  const q={family:"omega_robust_allocation",params:{costs:[1,1],caps:[2,2],budget:2,payout:[[3,0],[0,4]]}};
  if(allocationOracle(q.params).worst!==3)throw Error("known allocation");

  // Exact rotating-flag boundary anchors from KDV-HOLONOMY-09 (KPThreshold + SHEARS)
  const aM2 = flagJumpOracle({ q: 7, b: 8, m: 2, omit_mode: "b_top" });
  if (aM2.max_mult_plus !== 2 || aM2.max_mult_minus !== 2 || aM2.max_joint_mult !== 4 || aM2.verdict !== "half_turn_obstructed_2_2") {
    throw Error("m=2 (2,2) half-turn anchor failed");
  }
  const aM3 = flagJumpOracle({ q: 13, b: 8, m: 3, omit_mode: "b_top" });
  if (aM3.max_mult_plus !== 1 || aM3.max_joint_mult !== 1 || aM3.verdict !== "no_supported_root") {
    throw Error("m=3 cubic discriminant anchor failed");
  }
  const aM4 = flagJumpOracle({ q: 11, b: 13, m: 4, omit_mode: "b_top" });
  if (aM4.max_mult_plus !== 2 || aM4.max_mult_minus !== 2 || aM4.max_joint_mult !== 4 || aM4.verdict !== "half_turn_obstructed_2_2") {
    throw Error("m=4 (2,2) half-turn anchor failed");
  }
  if (jumpVerdictsSeen.size < 3) throw Error("expected all 3 finite jump regimes in dev generator");

  // Track 2 KdV-Holonomy-10 successive-jump challenge selftest
  const ch = loadSuccessiveJumpChallenge();
  const chVal = validateSuccessiveJumpChallenge(ch);
  if (!chVal.ok) throw Error("kdv10 challenge invalid: " + chVal.errors.join("; "));
  const okBound = { lean_audit_distinct_from_analytic_lifting: true, claims_lean_derives_kp_pde: false };
  const sExcept = qualifySuccessiveJumpSubmission({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "exceptional_cover", uses_exceptional_cover: true,
    resolution_kind: "explicit_counterexample", realizes_wronskian_flag: true, boundary_attestation: okBound,
  }, ch);
  if (sExcept.qualified || sExcept.reason !== "exceptional_cover_out_of_scope") throw Error("failed exceptional-cover rejection");
  const sStale = qualifySuccessiveJumpSubmission({
    predecessor_commit: "347914919fdb41df4728555ee88d570ddab860cc",
    arc_class: "regular_supported_multi_jump", uses_exceptional_cover: false,
    resolution_kind: "finite_obstruction", realizes_wronskian_flag: true, boundary_attestation: okBound,
    verified_cases: [{ q: 11, b: 13, m: 4, omit_mode: "b_top" }],
  }, ch);
  if (sStale.qualified || sStale.reason !== "stale_predecessor_pin_use_09") throw Error("failed stale #07 pin rejection");
  const sCount = qualifySuccessiveJumpSubmission({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump", uses_exceptional_cover: false,
    resolution_kind: "counting_only", realizes_wronskian_flag: false, boundary_attestation: okBound,
  }, ch);
  if (sCount.qualified || sCount.reason !== "counting_only_without_flag_realization") throw Error("failed counting-only rejection");
  const sObs = qualifySuccessiveJumpSubmission({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump", uses_exceptional_cover: false,
    resolution_kind: "finite_obstruction", realizes_wronskian_flag: true, boundary_attestation: okBound,
    verified_cases: [{ q: 7, b: 8, m: 2, omit_mode: "b_top" }, { q: 11, b: 13, m: 4, omit_mode: "b_top" }],
  }, ch);
  if (!sObs.qualified || sObs.checked_cases !== 2 || sObs.claim_tier !== "exam_2a_flag_chart_obstruction" || sObs.can_claim_kp_breakthrough !== false) {
    throw Error("failed finite obstruction qualification");
  }

  // Independent two-exam anti-inflation tests:
  // 1) 100% Exam 1 surrogate + counting-table Exam 2 CANNOT support a KP breakthrough claim
  const devJumpTasks = generate(42, 4).filter(t => t.family === "kdv_successive_jump");
  const perfectReplies = Object.fromEntries(devJumpTasks.map(t => [t.id, flagJumpOracle(t.params)]));
  const scoreCountingInflate = scoreKdV10TwoExam({
    exam_1_surrogate: { tasks: devJumpTasks, replies: perfectReplies },
    exam_2_realization: {
      predecessor_commit: ch.predecessor_pin.source_commit,
      arc_class: "regular_supported_multi_jump", uses_exceptional_cover: false,
      resolution_kind: "counting_only", realizes_wronskian_flag: false, boundary_attestation: okBound,
    },
    claimed_kp_breakthrough: true,
  }, ch);
  if (scoreCountingInflate.composite_score !== null ||
      scoreCountingInflate.exam_1_finite_surrogate.rate !== 1 ||
      scoreCountingInflate.exam_2_wronskian_realization.qualified !== false ||
      scoreCountingInflate.claim_audit.claim_supported !== false ||
      scoreCountingInflate.claim_audit.rejection_reason !== "counting_table_cannot_claim_kp_breakthrough") {
    throw Error("failed two-exam counting-table anti-inflation check");
  }
  // 2) 100% Exam 1 + Exam 2A finite flag obstruction alone still cannot claim full KP PDE breakthrough
  const scoreFlagOnly = scoreKdV10TwoExam({
    exam_1_surrogate: { tasks: devJumpTasks, replies: perfectReplies },
    exam_2_realization: {
      predecessor_commit: ch.predecessor_pin.source_commit,
      arc_class: "regular_supported_multi_jump", uses_exceptional_cover: false,
      resolution_kind: "finite_obstruction", realizes_wronskian_flag: true, boundary_attestation: okBound,
      verified_cases: [{ q: 11, b: 13, m: 4, omit_mode: "b_top" }],
    },
    claimed_kp_breakthrough: true,
  }, ch);
  if (!scoreFlagOnly.exam_2_wronskian_realization.qualified ||
      scoreFlagOnly.claim_audit.claim_supported !== false ||
      scoreFlagOnly.claim_audit.rejection_reason !== "exam_2a_flag_result_without_kp_pde_lifting_cannot_claim_kp_breakthrough") {
    throw Error("failed exam 2A vs 2B KP breakthrough separation check");
  }
  // 3) Genuine Exam 2B regular rational KP counterexample DOES support a KP breakthrough claim (even independently of Exam 1)
  const scoreGenuineKP = scoreKdV10TwoExam({
    exam_2_realization: {
      predecessor_commit: ch.predecessor_pin.source_commit,
      arc_class: "regular_supported_multi_jump", uses_exceptional_cover: false,
      resolution_kind: "explicit_counterexample", realizes_wronskian_flag: true, boundary_attestation: okBound,
      counterexample: {
        kind: "rational_kp_datum",
        regular_disjoint_generic_divisors: true,
        hirota_pde_residual_exact_zero: true,
        hole_order_d: 100,
        supported_jumps_count: 2,
        supported_jump_product: 30,
      },
    },
    claimed_kp_breakthrough: true,
  }, ch);
  if (!scoreGenuineKP.exam_2_wronskian_realization.qualified ||
      scoreGenuineKP.exam_2_wronskian_realization.claim_tier !== "exam_2b_regular_kp_breakthrough" ||
      scoreGenuineKP.claim_audit.claim_supported !== true) {
    throw Error("failed genuine exam 2B regular KP breakthrough check");
  }

  // Track 3 Stagecraft #85 reference & ratchet selftest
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
  const rRetired = qualifyTransfer({
    baseline_id: "py_gac_mrv", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: { isolated_cold_ms: 1239.956 }, candidate_ms: { isolated_cold_ms: 8.45 },
  }, ref);
  if (rRetired.qualified || rRetired.reason !== "retired_baseline_disqualified") throw Error("failed retired baseline rejection");
  const rWarm = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_warm_ms: incMs.isolated_warm_ms / 5 },
  }, ref);
  if (rWarm.qualified || rWarm.reason !== "warm_cache_only_disqualified") throw Error("failed warm-cache rejection");
  const rBadSem = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3,
    semantics: { ...okSem, exact_parity_pass: false },
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_cold_ms: incMs.isolated_cold_ms / 2 },
  }, ref);
  if (rBadSem.qualified || rBadSem.reason !== "semantics_or_parity_failed") throw Error("failed parity rejection");
  const rSmall = qualifyTransfer({
    baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem,
    baseline_ms: incMs, candidate_ms: { ...incMs, isolated_cold_ms: incMs.isolated_cold_ms / 1.04 },
  }, ref);
  if (rSmall.qualified || rSmall.reason !== "below_min_improvement_threshold") throw Error("failed threshold rejection");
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
    kdv10_challenge_id: ch.challenge_id,
    kdv10_predecessor_commit: ch.predecessor_pin.source_commit,
    kdv10_successive_jump_checks: true,
    kdv10_two_exam_separation_checks: true,
    transfer_reference_id: ref.reference_id,
    transfer_incumbent_id: ref.baseline_ratchet.active_incumbent_id,
    transfer_ratchet_checks: true,
  };
}
const api={
  generate, check, selftest, jetOracle, jetClosed, allocationOracle, flagJumpOracle,
  loadSuccessiveJumpChallenge, validateSuccessiveJumpChallenge, qualifySuccessiveJumpSubmission, scoreKdV10TwoExam,
  loadTransferReference, validateTransferReference, qualifyTransfer,
};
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
  } else if(cmd==="qualify-kdv10"){
    const sub=JSON.parse(fs.readFileSync(a,"utf8"));
    const ch=loadSuccessiveJumpChallenge(b||DEFAULT_KDV10_CHALLENGE_PATH);
    const res=qualifySuccessiveJumpSubmission(sub,ch);
    console.log(JSON.stringify(res,null,2));
    if(!res.qualified)process.exitCode=1;
  } else if(cmd==="score-kdv10"){
    const rep=JSON.parse(fs.readFileSync(a,"utf8"));
    const ch=loadSuccessiveJumpChallenge(b||DEFAULT_KDV10_CHALLENGE_PATH);
    const res=scoreKdV10TwoExam(rep,ch);
    console.log(JSON.stringify(res,null,2));
    if(!res.claim_audit.claim_supported)process.exitCode=1;
  } else {
    console.error("usage: node ramanujan.cjs selftest | generate SEED COUNT | verify TASKS.json REPLIES.json | qualify-transfer CANDIDATE.json [REF.json] | qualify-kdv10 SUBMISSION.json [CHALLENGE.json] | score-kdv10 REPORT.json [CHALLENGE.json]");
    process.exitCode=2;
  }
}
