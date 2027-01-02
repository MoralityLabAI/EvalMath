"use strict";
// RAManujan Bench v0.1: exact public development fixtures, not a sealed evaluation.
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
function selftest(){
  let cases=0; for(const task of generate(42,16).concat(generate(19,16))){
    if(task.family==="kdv_jet"){let a=jetOracle(task.params);if(a!==jetClosed(task.params)||!check(task,{coefficient:String(a)}).pass||check(task,{coefficient:String(a+1n)}).pass)throw Error("jet disagreement");}
    else {let r=allocationOracle(task.params);if(!check(task,r).pass||check(task,{counts:r.counts,worst:r.worst+1}).pass||check(task,{counts:Array(task.params.costs.length).fill(99),worst:r.worst}).pass)throw Error("allocation disagreement");}
    cases++;
  }
  const q={family:"omega_robust_allocation",params:{costs:[1,1],caps:[2,2],budget:2,payout:[[3,0],[0,4]]}};
  if(allocationOracle(q.params).worst!==3)throw Error("known allocation");
  return {cases,known_allocation:true,wrong_answer_checks:true,public_dev_only:true};
}
const api={generate,check,selftest,jetOracle,jetClosed,allocationOracle};
if(typeof module!=="undefined")module.exports=api;
if(typeof require!=="undefined"&&typeof module!=="undefined"&&require.main===module){
  const fs=require("node:fs");
  const [cmd,a,b]=process.argv.slice(2);
  if(cmd==="selftest")console.log(JSON.stringify(selftest()));
  else if(cmd==="generate")console.log(JSON.stringify(generate(Number(a||42),Number(b||8)),null,2));
  else if(cmd==="verify"){
    const tasks=JSON.parse(fs.readFileSync(a,"utf8")), replies=JSON.parse(fs.readFileSync(b,"utf8"));
    const rows=tasks.map(t=>({id:t.id,family:t.family,...check(t,replies[t.id])}));
    console.log(JSON.stringify({total:rows.length,passed:rows.filter(r=>r.pass).length,rows},null,2));
  } else { console.error("usage: node ramanujan.cjs selftest | generate SEED COUNT | verify TASKS.json REPLIES.json");process.exitCode=2; }
}
