// Reuse the production AWS/Terraform simulation validators; never call cloud APIs.
import {validateAWS} from '../dist/aws-model.js';
const chunks=[];
let n=0;
for await (const chunk of process.stdin) {
  n+=chunk.length;
  if(n>2_000_000) throw Error('Input too large');
  chunks.push(chunk);
}
const attempt=JSON.parse(Buffer.concat(chunks).toString('utf8'));
if(!['障害模擬','Terraform模擬'].includes(attempt?.type)) throw Error('Only simulation records are replayable');
validateAWS({attempts:[attempt],notes:{}});
process.stdout.write(JSON.stringify({adapter:attempt.type==='障害模擬'?'aws-blind':'terraform-blind',case:attempt.blind.caseId,passed:attempt.pass}));
