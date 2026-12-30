import {writeFileSync} from 'node:fs';
import {run} from './gym.mjs';
const receipt=run();
const out=process.argv[2]||'mandrel01-development.json';
writeFileSync(out,JSON.stringify(receipt,null,2)+'\n');
writeFileSync(out+'.pilot.json',JSON.stringify(receipt.pilot,null,2)+'\n');
console.log(JSON.stringify({parameters:receipt.parameters,history:receipt.history,summary:receipt.summary,checks:receipt.checks},null,2));
