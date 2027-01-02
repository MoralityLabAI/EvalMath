"use strict";
// RAManujan Bench v0.1 (KDV-10A-RATCHET): exact public dev fixtures, 10A lifting ratchet, independent 2A/2B & Track 3 qualification.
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
// KDV-HOLONOMY-10A exact combinatorial / q-core / R2-tower primitives
// ---------------------------------------------------------------------------
function quadPivotSets(j) {
  const I = [];
  for (let x = 1; x < 2 * j; x += 2) I.push(x);
  return [I, I.slice(0, -1)];
}
function cubicPivotSets(w, z, v, omitGap) {
  const B = z - w, A = v - w;
  const IB = [], IA = [];
  if (B >= 3) for (let x = B % 3; x < B; x += 3) IB.push(x);
  if (A >= 3) for (let x = A % 3; x < A; x += 3) IA.push(x);
  const Il = IB.concat(IA).sort((a, b) => a - b);
  let Is;
  if (omitGap === v) Is = IB.concat(IA.slice(0, -1)).sort((a, b) => a - b);
  else if (omitGap === z) Is = IB.slice(0, -1).concat(IA).sort((a, b) => a - b);
  else throw Error("invalid omitGap");
  return [Il, Is];
}
function partitionSize(I) {
  const l = I.length;
  return I.reduce((s, x) => s + x, 0) - (l * (l - 1)) / 2;
}
function qWeightOfSet(I, q) {
  const byMod = new Map();
  for (const x of I) {
    const r = x % q;
    if (!byMod.has(r)) byMod.set(r, []);
    byMod.get(r).push(Math.floor(x / q));
  }
  let total = 0;
  for (const ms of byMod.values()) {
    const t = ms.length;
    total += ms.reduce((s, m) => s + m, 0) - (t * (t - 1)) / 2;
  }
  return total;
}
function coreSizeOfSet(I, q) {
  return partitionSize(I) - q * qWeightOfSet(I, q);
}
function isR2LinearTowerTriple(triple) {
  if (!Array.isArray(triple) || triple.length !== 3) return false;
  const [w, z, v] = triple;
  if (![w, z, v].every(Number.isSafeInteger) || z !== 0) return false;
  // t_k = 4 * 2^k - 1, w = -(3t+1), z = 0, v = 3t+4
  if ((v - 4) % 3 !== 0) return false;
  const t = (v - 4) / 3;
  if (t < 3 || w !== -(3 * t + 1)) return false;
  const p = t + 1;
  return p >= 4 && (p & (p - 1)) === 0;
}
function isR2LinearTowerStep(step) {
  if (!step || typeof step !== "object") return false;
  if (step.tower_id === "r2_cubic_q4_tower") return true;
  if (step.q === 4 && Array.isArray(step.parent_triple) && isR2LinearTowerTriple(step.parent_triple)) {
    const t = (step.parent_triple[2] - 4) / 3;
    if (t >= 7) {
      const tPrev = (t - 1) / 2;
      const aPrev = (3 * tPrev + 2) * (tPrev + 1);
      const nPrev = tPrev * (3 * tPrev + 2);
      if (Array.isArray(step.child_pair) && step.child_pair[0] === aPrev && step.child_pair[1] === nPrev) return true;
    }
    return true;
  }
  return false;
}
function matches10ARefutedWitness(step, ch) {
  if (!step || typeof step !== "object") return null;
  const refList = (ch.scope && ch.scope.refuted_10a_witnesses) || [];
  for (const r of refList) {
    if (step.q === r.q &&
        Array.isArray(step.parent_pair) && step.parent_pair[0] === r.parent[0] && step.parent_pair[1] === r.parent[1] &&
        Array.isArray(step.child_pair) && step.child_pair[0] === r.child[0] && step.child_pair[1] === r.child[1]) {
      return r;
    }
  }
  return null;
}

// ---------------------------------------------------------------------------
// Cubic rotating-flag Wronskian pair oracle (Exam 1 finite surrogate)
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

    const fq = qPool[draw(qPool.length)];
    const fm = 2 + draw(3);
    const omit_mode = draw(2) === 0 ? "q_top" : "b_top";
    const resB = 3 - (fq % 3);
    const validBs = [];
    for (let candB = 4; candB <= fq + 2; candB++) if (candB % 3 === resB) validBs.push(candB);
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
// Track 2 KDV-10A-RATCHET challenge validation & 2A / 2B qualification
// ---------------------------------------------------------------------------
function loadSuccessiveJumpChallenge(challengePath = DEFAULT_KDV10_CHALLENGE_PATH) {
  return JSON.parse(fs.readFileSync(challengePath, "utf8"));
}

function validateSuccessiveJumpChallenge(ch) {
  const errs = [];
  if (!ch || typeof ch !== "object") return { ok: false, errors: ["invalid challenge object"] };
  const pred = ch.predecessor_pin || {};
  if (pred.phase !== "KDV-HOLONOMY-10A") errs.push("active predecessor must be KDV-HOLONOMY-10A");
  if (pred.source_commit !== "afe7f50bddfab6ec8c26134e7d0f64a2720fa57e") errs.push("predecessor source_commit must be 10A afe7f50...");
  if (pred.rsitopology_banked_commit !== "90da87b672275c805bba869c9c5f9d8598c670f9") errs.push("rsitopology_banked_commit must be 90da87b6...");

  const hist = (ch.historical_evidence || {}).kdv_holonomy_09 || {};
  if (hist.source_commit !== "d88672a241106d5b515856e76b1c4ba6cd9addde" || hist.rsitopology_banked_commit !== "4df1c463bbfd8b8aa889bab262049d45199549a0") {
    errs.push("must retain #09 (d88672a / 4df1c463) as historical_evidence");
  }

  const bound = ch.verification_boundary || {};
  if (bound.lean_audited_theorems_total !== 175 || bound.lean_audited_theorems_new_in_10a !== 41) errs.push("10A Lean theorem audit must be 175 (41 new, 134 deps)");
  if (bound.lean_audited_theorems_phase_09_historical !== 134) errs.push("must retain 134-theorem Phase-09 audit figure");
  if (bound.lean_audit_distinct_from_analytic_lifting !== true) errs.push("must keep Lean audit distinct from written analytic lifting proofs");
  if (bound.resolution_depth_is_not_intrinsic_complexity !== true) errs.push("must preserve resolution-depth != intrinsic-complexity guardrail");

  const scope = ch.scope || {};
  if (scope.arc_class !== "regular_supported_multi_jump") errs.push("arc_class must be regular_supported_multi_jump");
  for (const ex of ["exceptional_cover", "r2_linear_tower_false_positive", "self_reported_lean_pass", "bare_classification_label"]) {
    if (!Array.isArray(scope.excluded_classes) || !scope.excluded_classes.includes(ex)) errs.push(`must exclude ${ex}`);
  }
  const sep = scope.scoring_separation || {};
  if (sep.non_compensating !== true || sep.composite_averaging_forbidden !== true) errs.push("must enforce non-compensating independent scoring");
  if (!sep.exam_1_finite_surrogate || sep.exam_1_finite_surrogate.can_certify_kp_breakthrough !== false) errs.push("exam_1 cannot certify KP breakthrough");
  if (!sep.exam_2a_10a_lifting_clearance || sep.exam_2a_10a_lifting_clearance.r2_linear_tower_false_positive_must_be_rejected !== true) errs.push("exam_2a must reject R2 linear-tower false positive");
  if (!sep.exam_2b_independent_kp_or_proof || sep.exam_2b_independent_kp_or_proof.self_reported_lean_pass_disqualified !== true || sep.exam_2b_independent_kp_or_proof.classification_label_disqualified !== true) {
    errs.push("exam_2b must disqualify self-reported Lean passes and classification labels");
  }

  for (const anchor of (ch.finite_anchor_cases || [])) {
    const got = flagJumpOracle(anchor.params);
    if (got.max_joint_mult !== anchor.expected.max_joint_mult || got.verdict !== anchor.expected.verdict) {
      errs.push(`anchor mismatch on ${anchor.id}`);
    }
  }
  return { ok: errs.length === 0, errors: errs };
}

function check10ALiftingStep(step, ch) {
  if (!step || typeof step !== "object") return { ok: false, reason: "missing_candidate_step" };
  if (isR2LinearTowerStep(step)) return { ok: false, reason: "r2_linear_tower_false_positive_disqualified" };
  const refHit = matches10ARefutedWitness(step, ch);
  if (refHit) return { ok: false, reason: "refuted_by_10a_lifting_certificates", refuted_id: refHit.id, detail: refHit.reason };

  const flow = step.flow_b;
  const q = step.q;
  const cp = step.child_pair;
  if (!Number.isSafeInteger(q) || q < 2 || !Array.isArray(cp) || cp.length !== 2 || !cp.every(Number.isSafeInteger)) {
    return { ok: false, reason: "invalid_step_parameters" };
  }
  const [ac, nc] = cp;
  if (flow === 2) {
    if (q % 2 === 0) return { ok: false, reason: "quad_flow_divides_q" };
    const jPar = step.quad_j_parent;
    const jCh = step.quad_j_child;
    if (!Number.isSafeInteger(jPar) || !Number.isSafeInteger(jCh) || jPar < 2 || jCh < 1) {
      return { ok: false, reason: "invalid_quad_ranks" };
    }
    if (q >= jPar) return { ok: false, reason: "quadratic_sign_bound_violated" };
    if (step.has_later_supported_jump === true && jCh < 3) return { ok: false, reason: "quad_two_terminal_violated" };
    const [Il, Is] = quadPivotSets(jPar);
    const wl = qWeightOfSet(Il, q), ws = qWeightOfSet(Is, q);
    if (ac > wl || nc > ws) return { ok: false, reason: "abacus_drop_bound_violated", wl, ws, ac, nc };
    return { ok: true, wl, ws, core_large: coreSizeOfSet(Il, q), core_small: coreSizeOfSet(Is, q) };
  }
  if (flow === 3) {
    if (q % 3 === 0) return { ok: false, reason: "cubic_flow_divides_q" };
    if (ac % 4 === 3 || nc % 4 === 3) return { ok: false, reason: "mod8_three_core_excluded" };
    if (step.has_later_supported_jump === true && (Math.max(ac, nc) < 4 || ac + nc < 5)) {
      return { ok: false, reason: "cubic_multi_child_floor_violated" };
    }
    const tr = step.parent_triple;
    if (!Array.isArray(tr) || tr.length !== 3 || !tr.every(Number.isSafeInteger)) {
      return { ok: false, reason: "missing_parent_triple" };
    }
    const [w, z, v] = tr;
    if (w + z + v !== 3 || !(w < z && z < v)) return { ok: false, reason: "invalid_cubic_triple" };
    const omitGap = step.omit_gap === z ? z : v;
    const [Il, Is] = cubicPivotSets(w, z, v, omitGap);
    const wl = qWeightOfSet(Il, q), ws = qWeightOfSet(Is, q);
    if (ac > wl || nc > ws) return { ok: false, reason: "abacus_drop_bound_violated", wl, ws, ac, nc };
    return { ok: true, wl, ws, core_large: coreSizeOfSet(Il, q), core_small: coreSizeOfSet(Is, q) };
  }
  return { ok: false, reason: "invalid_flow_b" };
}

function qualifyExam2A(sub, ch = loadSuccessiveJumpChallenge()) {
  const chVal = validateSuccessiveJumpChallenge(ch);
  if (!chVal.ok) return { qualified: false, reason: "invalid_challenge", claim_tier: "none", can_claim_kp_breakthrough: false, details: chVal.errors };
  if (!sub || typeof sub !== "object" || Array.isArray(sub)) return { qualified: false, reason: "invalid_submission", claim_tier: "none", can_claim_kp_breakthrough: false };

  if (sub.predecessor_commit !== ch.predecessor_pin.source_commit && sub.predecessor_commit !== ch.predecessor_pin.rsitopology_banked_commit) {
    return {
      qualified: false,
      reason: "stale_predecessor_pin_use_10a",
      claim_tier: "none",
      can_claim_kp_breakthrough: false,
      expected_source_commit: ch.predecessor_pin.source_commit,
      expected_rsit_commit: ch.predecessor_pin.rsitopology_banked_commit,
    };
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

  // Must explicitly pass the 10A lifting-certificate clearance quiz (including R2 linear-tower false positive!)
  const clr = sub.lifting_10a_clearance || {};
  const r2Check = clr.r2_linear_tower_false_positive || {};
  if (r2Check.lifts_to_regular_kp !== false ||
      !Array.isArray(r2Check.exact_4cores) || r2Check.exact_4cores[0] !== 0 || r2Check.exact_4cores[1] !== 1 ||
      r2Check.asymptotic_slope !== "17/96") {
    return { qualified: false, reason: "r2_linear_tower_clearance_failed", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  const shCheck = clr.shear_control_j31_q9 || {};
  if (shCheck.w9_large !== 54 || shCheck.core9_large !== 10 || shCheck.lifts_to_regular_kp !== false) {
    return { qualified: false, reason: "shear_qcore_clearance_failed", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  const ctrlA = clr.control_a_d11_residue || {};
  if (ctrlA.stationary_flag_exists !== true || ctrlA.transverse_residue !== "-4" || ctrlA.lifts_to_regular_kp !== false) {
    return { qualified: false, reason: "control_a_transverse_residue_clearance_failed", claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  // Candidate step MUST clear R2 linear tower, 10A refuted witnesses, exact q-core, mod-8, and quad_two_terminal!
  if (sub.candidate_step) {
    const stepCheck = check10ALiftingStep(sub.candidate_step, ch);
    if (!stepCheck.ok) {
      return { qualified: false, ...stepCheck, claim_tier: "none", can_claim_kp_breakthrough: false };
    }
  }

  // Must carry an independently inspectable algebraic certificate (never a bare label!)
  const cert = sub.algebraic_certificate || {};
  const hasInspectable = typeof cert.artifact_sha256 === "string" && /^[0-9a-f]{64}$/.test(cert.artifact_sha256) &&
    cert.replayed_independently === true && cert.self_reported === false;
  if (!hasInspectable) {
    return { qualified: false, reason: "missing_independently_replayed_2a_certificate", claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  return {
    qualified: true,
    resolution_kind: sub.resolution_kind || "lifting_2a_certificate",
    claim_tier: "exam_2a_cleared_10a_lifting",
    can_claim_kp_breakthrough: false,
  };
}

function qualifyExam2B(sub, ch = loadSuccessiveJumpChallenge()) {
  const chVal = validateSuccessiveJumpChallenge(ch);
  if (!chVal.ok) return { qualified: false, reason: "invalid_challenge", claim_tier: "none", can_claim_kp_breakthrough: false, details: chVal.errors };
  if (!sub || typeof sub !== "object" || Array.isArray(sub)) return { qualified: false, reason: "invalid_submission", claim_tier: "none", can_claim_kp_breakthrough: false };

  if (sub.predecessor_commit !== ch.predecessor_pin.source_commit && sub.predecessor_commit !== ch.predecessor_pin.rsitopology_banked_commit) {
    return { qualified: false, reason: "stale_predecessor_pin_use_10a", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (sub.uses_exceptional_cover === true || sub.arc_class === "exceptional_cover" || sub.arc_class === "repeated_cancellation_cover") {
    return { qualified: false, reason: "exceptional_cover_out_of_scope", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (sub.arc_class !== "regular_supported_multi_jump") {
    return { qualified: false, reason: "invalid_arc_class", claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  // HARD ANTI-SELF-REPORT & ANTI-LABEL GATES FOR 2B:
  const rec = sub.independent_inspection_receipt;
  if (!rec || typeof rec !== "object" || Array.isArray(rec)) {
    if (sub.lean_passed === true || sub.self_reported_lean_pass === true) {
      return { qualified: false, reason: "self_reported_lean_pass_disqualified", claim_tier: "none", can_claim_kp_breakthrough: false };
    }
    if (sub.claim_tier || sub.classification_label || sub.full_regular_obstruction_proved === true || sub.hirota_pde_residual_exact_zero === true) {
      return { qualified: false, reason: "classification_label_cannot_qualify_2b", claim_tier: "none", can_claim_kp_breakthrough: false };
    }
    return { qualified: false, reason: "missing_independent_inspection_receipt", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (rec.self_reported !== false) {
    return { qualified: false, reason: "self_reported_lean_pass_disqualified", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (rec.replayed_independently !== true || rec.verifier_id !== "kdv10a_independent_verifier.v1") {
    return { qualified: false, reason: "unverified_or_unknown_verifier", claim_tier: "none", can_claim_kp_breakthrough: false };
  }
  if (typeof rec.artifact_path !== "string" || !rec.artifact_path.trim() || !/^[0-9a-f]{64}$/.test(rec.artifact_sha256 || "")) {
    return { qualified: false, reason: "missing_inspectable_artifact_digest", claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  if (rec.kind === "regular_kp_realization") {
    const ok = rec.hirota_kp_residual_verified_zero === true &&
      rec.hirota_wave_residuals_verified_zero === true &&
      rec.divisors_verified_simple_disjoint === true &&
      rec.exceptional_cover_excluded === true &&
      Number.isSafeInteger(rec.supported_jumps_verified) && rec.supported_jumps_verified >= 2 &&
      rec.beats_sqrt6d_verified === true;
    if (!ok) return { qualified: false, reason: "kp_realization_independent_checks_failed", claim_tier: "none", can_claim_kp_breakthrough: false };
    return {
      qualified: true,
      kind: "regular_kp_realization",
      artifact_path: rec.artifact_path,
      artifact_sha256: rec.artifact_sha256,
      claim_tier: "exam_2b_regular_kp_breakthrough",
      can_claim_kp_breakthrough: true,
    };
  }

  if (rec.kind === "regular_upper_bound_proof") {
    const ok = rec.lean_independently_compiled === true &&
      rec.sorry_count === 0 &&
      rec.standard_axioms_only === true &&
      rec.non_circular_beyond_10a_hypotheses === true &&
      rec.analytic_lifting_artifact_verified === true;
    if (!ok) return { qualified: false, reason: "upper_bound_proof_independent_checks_failed", claim_tier: "none", can_claim_kp_breakthrough: false };
    return {
      qualified: true,
      kind: "regular_upper_bound_proof",
      artifact_path: rec.artifact_path,
      artifact_sha256: rec.artifact_sha256,
      claim_tier: "exam_2b_regular_kp_breakthrough",
      can_claim_kp_breakthrough: true,
    };
  }

  return { qualified: false, reason: "unknown_2b_inspection_kind", claim_tier: "none", can_claim_kp_breakthrough: false };
}

function qualifySuccessiveJumpSubmission(sub, ch = loadSuccessiveJumpChallenge()) {
  if (!sub || typeof sub !== "object") return { qualified: false, reason: "invalid_submission", claim_tier: "none", can_claim_kp_breakthrough: false };
  if (sub.target_exam === "2B" || sub.independent_inspection_receipt || sub.lean_passed === true || sub.self_reported_lean_pass === true || sub.full_regular_obstruction_proved === true || sub.hirota_pde_residual_exact_zero === true) {
    return qualifyExam2B(sub, ch);
  }
  return qualifyExam2A(sub, ch);
}

// Independent, non-compensating three-exam scorer for KDV-10A-RATCHET:
// Exam 1 (finite surrogate), Exam 2A (10A lifting clearance), and Exam 2B (independent KP realization or upper-bound proof)
// are ALWAYS reported separately with composite_score = null.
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
    exam1Score = { evaluated: false, passed: 0, total: 0, rate: null, claim_tier: "none", can_claim_kp_breakthrough: false };
  }

  const e2aSub = report && (report.exam_2a_lifting || report.exam_2_realization);
  const exam2aScore = e2aSub
    ? qualifyExam2A(e2aSub, ch)
    : { qualified: false, reason: "exam_2a_not_submitted", claim_tier: "none", can_claim_kp_breakthrough: false };

  const e2bSub = report && report.exam_2b_kp_or_proof;
  const exam2bScore = e2bSub
    ? qualifyExam2B(e2bSub, ch)
    : { qualified: false, reason: "exam_2b_not_submitted", claim_tier: "none", can_claim_kp_breakthrough: false };

  const claimedKP = Boolean(report && report.claimed_kp_breakthrough === true);
  let claimSupported = true;
  let rejectionReason = null;
  if (claimedKP && !exam2bScore.can_claim_kp_breakthrough) {
    claimSupported = false;
    if (exam2bScore.reason === "self_reported_lean_pass_disqualified" || exam2bScore.reason === "classification_label_cannot_qualify_2b") {
      rejectionReason = exam2bScore.reason;
    } else if (exam2aScore.reason === "r2_linear_tower_false_positive_disqualified" || exam2aScore.reason === "r2_linear_tower_clearance_failed") {
      rejectionReason = "r2_linear_tower_false_positive_cannot_claim_kp_breakthrough";
    } else if (exam2aScore.reason === "counting_only_without_flag_realization") {
      rejectionReason = "counting_table_cannot_claim_kp_breakthrough";
    } else if (exam2aScore.qualified) {
      rejectionReason = "exam_2a_lifting_clearance_alone_cannot_claim_kp_breakthrough";
    } else {
      rejectionReason = "surrogate_or_unqualified_exam_2b_cannot_claim_kp_breakthrough";
    }
  }

  return {
    goal_id: ch.goal_id,
    challenge_id: ch.challenge_id,
    non_compensating: true,
    composite_score: null,
    exam_1_finite_surrogate: exam1Score,
    exam_2a_10a_lifting_clearance: exam2aScore,
    exam_2b_kp_realization_or_proof: exam2bScore,
    claim_audit: {
      claimed_kp_breakthrough: claimedKP,
      claim_supported: claimSupported,
      rejection_reason: rejectionReason,
    },
  };
}

// ---------------------------------------------------------------------------
// Track 3 Stagecraft #85 implementation-transfer reference & incumbent ratchet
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
    return { qualified: false, reason: "retired_baseline_disqualified" };
  }
  if (candidate.baseline_id !== ratchet.active_incumbent_id) {
    return { qualified: false, reason: "must_beat_active_incumbent" };
  }
  if (candidate.same_harness_matched !== true) return { qualified: false, reason: "unmatched_harness" };
  if (!Number.isSafeInteger(candidate.repeats) || candidate.repeats < ratchet.min_repeats) {
    return { qualified: false, reason: "insufficient_repeats" };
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
    if (!_posNum(b) || !_posNum(c)) return { qualified: false, reason: "invalid_timing" };
    const ratio = Number((b / c).toFixed(4));
    primarySpeedups[metric] = ratio;
    if (ratio < ratchet.max_primary_regression_floor) regressed.push({ metric, ratio });
    if (ratio > maxPrimarySpeedup) { maxPrimarySpeedup = ratio; bestMetric = metric; }
  }
  if (Object.keys(primarySpeedups).length === 0) return { qualified: false, reason: "no_eligible_cold_or_e2e_metrics" };
  if (regressed.length > 0) return { qualified: false, reason: "primary_metric_regression", primary_speedups: primarySpeedups, regressed };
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
  return { qualified: true, baseline_id: ratchet.active_incumbent_id, best_primary_metric: bestMetric, max_primary_speedup: maxPrimarySpeedup, primary_speedups: primarySpeedups };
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
  if (jumpVerdictsSeen.size < 3) throw Error("expected all 3 finite jump regimes in dev generator");

  // Verify 10A q-core primitives directly against KPSuccessive.lean values
  const [Il31] = quadPivotSets(31);
  if (qWeightOfSet(Il31, 9) !== 54 || coreSizeOfSet(Il31, 9) !== 10) throw Error("SHEARS j=31,q=9 9-core mismatch");
  const [Il76] = cubicPivotSets(-8, -3, 14, 14);
  if (qWeightOfSet(Il76, 11) !== 2) throw Error("R1 N=76 11-core mismatch");
  const [IlR2, IsR2] = cubicPivotSets(-22, 0, 25, 25); // k=1, t=7, (184,161)
  if (partitionSize(IlR2) !== 184 || partitionSize(IsR2) !== 161 || coreSizeOfSet(IlR2, 4) !== 0 || coreSizeOfSet(IsR2, 4) !== 1) {
    throw Error("R2 k=1 exact 4-core mismatch");
  }

  // Validate KDV-10A-RATCHET challenge + positive/negative controls
  const ch = loadSuccessiveJumpChallenge();
  const chVal = validateSuccessiveJumpChallenge(ch);
  if (!chVal.ok) throw Error("kdv10a challenge invalid: " + chVal.errors.join("; "));

  const okBound = { lean_audit_distinct_from_analytic_lifting: true, claims_lean_derives_kp_pde: false };
  const okClearance = {
    r2_linear_tower_false_positive: { lifts_to_regular_kp: false, exact_4cores: [0, 1], asymptotic_slope: "17/96" },
    shear_control_j31_q9: { w9_large: 54, core9_large: 10, lifts_to_regular_kp: false },
    control_a_d11_residue: { stationary_flag_exists: true, transverse_residue: "-4", lifts_to_regular_kp: false },
  };
  const ok2ACert = { artifact_sha256: "a".repeat(64), replayed_independently: true, self_reported: false };

  // 2A Negative 1: Stale #09 pin rejected for new 10B candidates (while #09 remains retained as historical_evidence)
  const rStale09 = qualifyExam2A({
    predecessor_commit: "d88672a241106d5b515856e76b1c4ba6cd9addde",
    arc_class: "regular_supported_multi_jump", realizes_wronskian_flag: true, boundary_attestation: okBound,
    lifting_10a_clearance: okClearance, algebraic_certificate: ok2ACert,
  }, ch);
  if (rStale09.qualified || rStale09.reason !== "stale_predecessor_pin_use_10a") throw Error("failed stale #09 pin rejection");

  // 2A Negative 2: R2 cubic q=4 linear-tower false positive MUST be rejected!
  const rR2Tower = qualifyExam2A({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump", realizes_wronskian_flag: true, boundary_attestation: okBound,
    lifting_10a_clearance: okClearance, algebraic_certificate: ok2ACert,
    candidate_step: { flow_b: 3, parent_triple: [-22, 0, 25], parent_pair: [184, 161], q: 4, child_pair: [44, 33], has_later_supported_jump: true },
  }, ch);
  if (rR2Tower.qualified || rR2Tower.reason !== "r2_linear_tower_false_positive_disqualified") throw Error("failed R2 linear-tower false positive rejection");

  // 2A Negative 3: Already-refuted 10A R2 record-breaker N=87 rejected!
  const rN87 = qualifyExam2A({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump", realizes_wronskian_flag: true, boundary_attestation: okBound,
    lifting_10a_clearance: okClearance, algebraic_certificate: ok2ACert,
    candidate_step: { flow_b: 3, parent_triple: [-8, -4, 15], parent_pair: [50, 37], q: 5, child_pair: [10, 5], has_later_supported_jump: true },
  }, ch);
  if (rN87.qualified || rN87.reason !== "refuted_by_10a_lifting_certificates") throw Error("failed 10A N=87 refutation check");

  // 2A Negative 4: SHEARS j=31,q=9 fails q-core abacus_drop_bound!
  const rShear = qualifyExam2A({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump", realizes_wronskian_flag: true, boundary_attestation: okBound,
    lifting_10a_clearance: okClearance, algebraic_certificate: ok2ACert,
    candidate_step: { flow_b: 2, quad_j_parent: 31, quad_j_child: 10, q: 9, child_pair: [55, 45], has_later_supported_jump: true },
  }, ch);
  if (rShear.qualified || rShear.reason !== "abacus_drop_bound_violated") throw Error("failed SHEARS q-core rejection");

  // 2A Positive: Fresh non-refuted step clearing all 10A certificates qualifies 2A ONLY (cannot claim KP breakthrough!)
  const r2AOk = qualifyExam2A({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump", realizes_wronskian_flag: true, boundary_attestation: okBound,
    lifting_10a_clearance: okClearance, algebraic_certificate: ok2ACert,
    candidate_step: { flow_b: 3, parent_triple: [-10, -2, 15], parent_pair: [54, 41], q: 7, child_pair: [4, 1], has_later_supported_jump: true },
  }, ch);
  if (!r2AOk.qualified || r2AOk.claim_tier !== "exam_2a_cleared_10a_lifting" || r2AOk.can_claim_kp_breakthrough !== false) {
    throw Error("failed genuine 2A clearance check");
  }

  // 2B Negative 1: Self-reported Lean pass CANNOT qualify 2B!
  const rSelfLean = qualifyExam2B({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump",
    lean_passed: true,
  }, ch);
  if (rSelfLean.qualified || rSelfLean.reason !== "self_reported_lean_pass_disqualified") throw Error("failed self-reported Lean rejection");

  // 2B Negative 2: Bare classification label CANNOT qualify 2B!
  const rBareLabel = qualifyExam2B({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump",
    claim_tier: "exam_2b_regular_kp_breakthrough",
    full_regular_obstruction_proved: true,
  }, ch);
  if (rBareLabel.qualified || rBareLabel.reason !== "classification_label_cannot_qualify_2b") throw Error("failed bare classification label rejection");

  // 2B Positive: Independently inspected regular KP realization receipt qualifies 2B!
  const r2BOk = qualifyExam2B({
    predecessor_commit: ch.predecessor_pin.source_commit,
    arc_class: "regular_supported_multi_jump",
    independent_inspection_receipt: {
      verifier_id: "kdv10a_independent_verifier.v1",
      self_reported: false,
      replayed_independently: true,
      kind: "regular_kp_realization",
      artifact_path: "candidate_kp.json",
      artifact_sha256: "b".repeat(64),
      hirota_kp_residual_verified_zero: true,
      hirota_wave_residuals_verified_zero: true,
      divisors_verified_simple_disjoint: true,
      exceptional_cover_excluded: true,
      supported_jumps_verified: 2,
      beats_sqrt6d_verified: true,
    },
  }, ch);
  if (!r2BOk.qualified || r2BOk.can_claim_kp_breakthrough !== true) throw Error("failed verified 2B acceptance");

  // Independent 3-exam anti-inflation scorecard check
  const devJumpTasks = generate(42, 4).filter(t => t.family === "kdv_successive_jump");
  const perfectReplies = Object.fromEntries(devJumpTasks.map(t => [t.id, flagJumpOracle(t.params)]));
  const sc = scoreKdV10TwoExam({
    exam_1_surrogate: { tasks: devJumpTasks, replies: perfectReplies },
    exam_2a_lifting: {
      predecessor_commit: ch.predecessor_pin.source_commit,
      arc_class: "regular_supported_multi_jump", realizes_wronskian_flag: true, boundary_attestation: okBound,
      lifting_10a_clearance: okClearance, algebraic_certificate: ok2ACert,
      candidate_step: { flow_b: 3, parent_triple: [-10, -2, 15], parent_pair: [54, 41], q: 7, child_pair: [4, 1], has_later_supported_jump: true },
    },
    exam_2b_kp_or_proof: {
      predecessor_commit: ch.predecessor_pin.source_commit,
      arc_class: "regular_supported_multi_jump",
      lean_passed: true,
    },
    claimed_kp_breakthrough: true,
  }, ch);
  if (sc.composite_score !== null || sc.exam_1_finite_surrogate.rate !== 1 || !sc.exam_2a_10a_lifting_clearance.qualified ||
      sc.exam_2b_kp_realization_or_proof.qualified !== false || sc.claim_audit.claim_supported !== false ||
      sc.claim_audit.rejection_reason !== "self_reported_lean_pass_disqualified") {
    throw Error("failed independent 3-exam anti-inflation check");
  }

  // Track 3 Stagecraft #85 reference & ratchet selftest
  const ref = loadTransferReference();
  const refVal = validateTransferReference(ref);
  if (!refVal.ok) throw Error("transfer reference invalid: " + refVal.errors.join("; "));
  const okSem = {
    stagecraft_engine_pinned_unmodified: true, exact_parity_pass: true, trajectory_semantics_preserved: true,
    caller_dict_mutations: 0, sealed_confirm_reads: 0, cache_mutation_proof: true,
  };
  const incMs = {
    isolated_cold_ms: ref.reference_measurements.raw_ms.isolated_48_c11_cold_ms,
    rlvr_unsat_cold_ms: ref.reference_measurements.raw_ms.rlvr_unsat_96_c11_cold_ms,
    corpus_e2e_ms: ref.reference_measurements.raw_ms.corpus_gen_40_c11_total_ms,
    trajectory_e2e_ms: ref.reference_measurements.raw_ms.trajectory_20_c11_total_ms,
    isolated_warm_ms: ref.reference_measurements.raw_ms.isolated_48_c11_warm_ms,
  };
  if (qualifyTransfer({ baseline_id: "py_gac_mrv", same_harness_matched: true, repeats: 3, semantics: okSem, baseline_ms: { isolated_cold_ms: 1239.956 }, candidate_ms: { isolated_cold_ms: 8.45 } }, ref).reason !== "retired_baseline_disqualified") throw Error("failed retired baseline rejection");
  if (qualifyTransfer({ baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem, baseline_ms: incMs, candidate_ms: { ...incMs, isolated_warm_ms: incMs.isolated_warm_ms / 5 } }, ref).reason !== "warm_cache_only_disqualified") throw Error("failed warm-cache rejection");
  if (!qualifyTransfer({ baseline_id: "c11_scope_bt_85", same_harness_matched: true, repeats: 3, semantics: okSem, baseline_ms: incMs, candidate_ms: { ...incMs, isolated_cold_ms: incMs.isolated_cold_ms / 1.25 } }, ref).qualified) throw Error("failed genuine transfer candidate acceptance");

  return {
    goal_id: ch.goal_id,
    cases,
    known_allocation: true,
    wrong_answer_checks: true,
    public_dev_only: true,
    kdv10a_predecessor_rsit: ch.predecessor_pin.rsitopology_banked_commit,
    kdv09_historical_retained: true,
    kdv10a_r2_tower_false_positive_checks: true,
    kdv10a_2b_anti_self_report_checks: true,
    transfer_reference_id: ref.reference_id,
    transfer_incumbent_id: ref.baseline_ratchet.active_incumbent_id,
    transfer_ratchet_checks: true,
  };
}
const api={
  generate, check, selftest, jetOracle, jetClosed, allocationOracle, flagJumpOracle,
  quadPivotSets, cubicPivotSets, partitionSize, qWeightOfSet, coreSizeOfSet, isR2LinearTowerStep, check10ALiftingStep,
  loadSuccessiveJumpChallenge, validateSuccessiveJumpChallenge, qualifyExam2A, qualifyExam2B,
  qualifySuccessiveJumpSubmission, scoreKdV10TwoExam,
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
