// EVALSA-08 finite curriculum selection and representational control. Node >=20.
import {readFileSync} from 'node:fs';
function seq(n){return Array.from({length:n},(_,i)=>i)}

function sum(xs){return xs.reduce((a,b)=>a+b,0)}

function check(p,m){if(!p)throw Error(m)}

function pop(x){let n=0;while(x){x&=x-1;n++}return n}

function parity(x){return pop(x)%2}

function rank(rows){const piv=[0,0,0];let r=0;for(let x of rows)for(let i=2;i>=0;i--)if(x&(1<<i)){if(piv[i])x^=piv[i];else{piv[i]=x;r++;break}}return r}

function outcome(e,h){return e.rows.reduce((x,r,i)=>x|(parity(r&h)<<i),0)}

function labels(menu,S,h){return menu.filter((_,i)=>S&(1<<i)).map(e=>outcome(e,h)).join(",")}

function groups(menu,S,w){const g=new Map();for(let h=0;h<w.length;h++){const key=labels(menu,S,h);if(!g.has(key))g.set(key,[]);g.get(key).push(h)}return [...g.values()]}

function risk(menu,S,w,targets){return sum(groups(menu,S,w).map(g=>sum(targets.map(t=>{const p=sum(g.filter(h=>parity(t&h)).map(h=>w[h])),n=sum(g.filter(h=>!parity(t&h)).map(h=>w[h]));return Math.min(p,n)}))))}

function entropy(m){const n=sum(m);return n?sum(m.filter(x=>x>0).map(x=>-(x/n)*Math.log2(x/n))):0}

function conditionalEntropy(menu,S,w,targets){const n=sum(w);return sum(groups(menu,S,w).map(g=>{const masses=new Map();for(const h of g){const k=targets.map(t=>parity(t&h)).join("");masses.set(k,(masses.get(k)||0)+w[h])}return sum(g.map(h=>w[h]))/n*entropy([...masses.values()])}))}

function cost(menu,S){return sum(menu.filter((_,i)=>S&(1<<i)).map(e=>e.cost))}

function conflictCover(menu,S,targets){for(let h=0;h<8;h++)for(let j=h+1;j<8;j++)if(targets.some(t=>parity(t&h)!==parity(t&j))&&labels(menu,S,h)===labels(menu,S,j))return false;return true}

function optimum(menu,w,targets,B){let best=0,R=risk(menu,0,w,targets);for(let S=1;S<2**menu.length;S++){if(cost(menu,S)>B)continue;const q=risk(menu,S,w,targets);if(q<R||(q===R&&cost(menu,S)<cost(menu,best))){best=S;R=q}}return best}

function greedy(menu,w,targets,B,mode){let S=0;const val=s=>mode==="risk"?risk(menu,s,w,targets):conditionalEntropy(menu,s,w,mode==="full"?[1,2,4]:targets);while(true){let best=-1,gain=1e-10;const before=val(S);for(let j=0;j<menu.length;j++){if(S&(1<<j)||cost(menu,S)+menu[j].cost>B)continue;const g=(before-val(S|(1<<j)))/menu[j].cost;if(g>gain+1e-10){gain=g;best=j}}if(best<0)return S;S|=1<<best}}

function baseline(menu,B){let S=0;for(let j=0;j<menu.length;j++)if(cost(menu,S)+menu[j].cost<=B)S|=1<<j;return S}

function rankSweep(){let checks=0,zero=0;const menu=seq(7).map(i=>({rows:[i+1],cost:1})),w=Array(8).fill(1);for(let S=0;S<128;S++){const rows=menu.filter((_,i)=>S&(1<<i)).flatMap(e=>e.rows),r=rank(rows);check(groups(menu,S,w).length===2**r,"partition rank");for(let t=1;t<8;t++){const covered=rank([...rows,t])===r,loss=risk(menu,S,w,[t]);check(loss===(covered?0:4),"target span criterion");check(conflictCover(menu,S,[t])===covered,"pair separator");checks++;if(covered)zero++}}return {checks,zero}}

function submodularSweep(){const menus=[seq(7).map(i=>({rows:[i+1],cost:1})),[{rows:[1],cost:1},{rows:[2],cost:1},{rows:[4],cost:1},{rows:[1,2],cost:2},{rows:[3,4],cost:2}]],priors=[Array(8).fill(1),[1,2,1,3,2,4,1,2]];let fullChecks=0,targetViolations=0,targetChecks=0;for(const menu of menus)for(const w of priors){const N=2**menu.length,F=seq(N).map(S=>conditionalEntropy(menu,S,w,[1,2,4])),T=seq(N).map(S=>conditionalEntropy(menu,S,w,[3]));for(let A=0;A<N;A++)for(let B=0;B<N;B++)if((A&B)===A)for(let j=0;j<menu.length;j++)if(!(B&(1<<j))){const bit=1<<j,fg=F[A]-F[A|bit],fh=F[B]-F[B|bit],tg=T[A]-T[A|bit],th=T[B]-T[B|bit];check(fg+1e-9>=fh,"full H entropy submodular");fullChecks++;targetChecks++;if(tg+1e-9<th)targetViolations++}}return {fullChecks,targetChecks,targetViolations}}

function makeMenus(){return [[{rows:[1],cost:1},{rows:[2],cost:1},{rows:[4],cost:1},{rows:[3],cost:3},{rows:[5],cost:3},{rows:[6],cost:3}],[{rows:[4],cost:1},{rows:[1],cost:2},{rows:[2],cost:2},{rows:[1,2],cost:3},{rows:[3,4],cost:4},{rows:[7],cost:3}],[{rows:[1],cost:1},{rows:[1],cost:1},{rows:[2],cost:1},{rows:[4],cost:2},{rows:[2,4],cost:2},{rows:[7],cost:4}]]}

function sweep(){let cases=0,coverChecks=0,strictRisk=0,strictTarget=0,strictFull=0,strictFixed=0;const totals={oracle:{risk:0,cost:0,information:0},riskGreedy:{risk:0,cost:0,information:0},targetIG:{risk:0,cost:0,information:0},fullIG:{risk:0,cost:0,information:0},fixed:{risk:0,cost:0,information:0},blind:{risk:0,cost:0,information:0}};let witness=null;for(const menu of makeMenus())for(const w of [Array(8).fill(1),[1,2,1,3,2,4,1,2],[4,1,3,1,4,1,3,1]])for(const targets of [[1],[3],[7],[1,2,4],[3,5,6],[1,7]]){for(let S=0;S<2**menu.length;S++){check((risk(menu,S,w,targets)===0)===conflictCover(menu,S,targets),"target conflict cover");coverChecks++}for(let B=1;B<=6;B++){const selected={oracle:optimum(menu,w,targets,B),riskGreedy:greedy(menu,w,targets,B,"risk"),targetIG:greedy(menu,w,targets,B,"target"),fullIG:greedy(menu,w,targets,B,"full"),fixed:baseline(menu,B),blind:0};const best=risk(menu,selected.oracle,w,targets);for(const [k,S] of Object.entries(selected)){const loss=risk(menu,S,w,targets);check(cost(menu,S)<=B&&loss>=best,"budget or optimum");totals[k].risk+=loss/(sum(w)*targets.length);totals[k].cost+=cost(menu,S);totals[k].information+=conditionalEntropy(menu,0,w,targets)-conditionalEntropy(menu,S,w,targets)}if(best<risk(menu,selected.riskGreedy,w,targets))strictRisk++;if(best<risk(menu,selected.targetIG,w,targets))strictTarget++;if(best<risk(menu,selected.fullIG,w,targets))strictFull++;if(best<risk(menu,selected.fixed,w,targets))strictFixed++;if(!witness&&targets[0]===3&&targets.length===1&&w.every(x=>x===1)&&B===2&&best===0){witness={menu,w,targets,B,selected,loss:Object.fromEntries(Object.entries(selected).map(([k,S])=>[k,risk(menu,S,w,targets)/sum(w)]))}}cases++}}for(const k of Object.keys(totals))for(const m of Object.keys(totals[k]))totals[k][m]=Number((totals[k][m]/cases).toFixed(6));return {cases,coverChecks,strictRisk,strictTarget,strictFull,strictFixed,means:totals,witness}}

function sigmoid(z){return 1/(1+Math.exp(-z))}

function student(interaction){const examples=[[-1,-1],[-1,1],[1,-1],[1,1]].map(([x,y])=>({x:interaction?[1,x,y,x*y]:[1,x,y],label:x*y===1?1:0}));const weights=Array(examples[0].x.length).fill(0);for(let epoch=0;epoch<400;epoch++){let grad=weights.map(()=>0);for(const e of examples){const p=sigmoid(sum(e.x.map((x,j)=>x*weights[j])));for(let j=0;j<weights.length;j++)grad[j]+=(p-e.label)*e.x[j]}for(let j=0;j<weights.length;j++)weights[j]-=.5*grad[j]/examples.length}let correct=0,nll=0;for(const e of examples){const p=sigmoid(sum(e.x.map((x,j)=>x*weights[j])));correct+=Number((p>=.5?1:0)===e.label);nll-=Math.log(e.label?p:1-p)}return {accuracy:correct/examples.length,nll:Number((nll/examples.length).toFixed(8)),weights:weights.map(x=>Number(x.toFixed(8)))}}

function studentControl(){const affine=student(false),interaction=student(true);check(affine.accuracy===.5&&interaction.accuracy===1,"student control");return {scope:"four input XOR fit, training support evaluation, no held-out neural transfer",affine,interaction}}

function traceControl(){const w=Array(8).fill(1),targets=[3],menu=[{rows:[4],cost:1},{rows:[4],cost:1},{rows:[1,2,4],cost:3}];const rows=[0,1,3,4,5].map(S=>({mask:S,cost:cost(menu,S),risk:risk(menu,S,w,targets)/sum(w),targetBits:conditionalEntropy(menu,0,w,targets)-conditionalEntropy(menu,S,w,targets),mechanismBits:3-conditionalEntropy(menu,S,w,[1,2,4])}));check(rows[1].targetBits===0&&rows[2].mechanismBits===1&&rows[3].targetBits===1,"trace information");return rows}

function report(){return {rank:rankSweep(),entropy:submodularSweep(),curriculum:sweep(),student:studentControl(),trace:traceControl()}}

export {risk,conditionalEntropy,optimum,greedy,conflictCover,report};
if(process.argv.includes('--check')){const r=report(),expected=JSON.parse(readFileSync(new URL('./report.json',import.meta.url),'utf8'));check(JSON.stringify(r)===JSON.stringify(expected),'receipt mismatch');console.log(JSON.stringify(r,null,2));}
