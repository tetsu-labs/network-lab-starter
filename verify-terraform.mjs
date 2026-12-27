import assert from 'node:assert/strict';
import {labs,faults} from './dist/terraform-data.js';
import {startBlind,stepBlind,finishBlind} from './dist/aws-blind.js';
import {mergeAWSBackup,validateAWS,awsSummary,awsIncident} from './dist/aws-model.js';
assert.deepEqual(labs.map(x=>x.id),Array.from({length:10},(_,i)=>i+1));
assert.equal(labs.filter(x=>x.kind==='local').length,3);
for(const l of labs){assert(l.steps.length&&l.accept.length);for(const [path,code] of Object.entries(l.files)){assert(!path.includes('..'));assert(code.trim());assert(!/access_key\s*=|secret_key\s*=/.test(code))}}
const attempts=[];
for(const [i,c] of faults.entries()){
 const d=startBlind(attempts,1000,()=>0,[],faults);
 assert.equal(d.caseId,c.id);assert.equal(d.first,true);
 assert.throws(()=>stepBlind(d,'diagnose',c.cause,1001,faults));
 stepBlind(d,'observe','',2000,faults);stepBlind(d,'diagnose',c.cause,3000,faults);
 stepBlind(d,'repair',c.fix,4000,faults);stepBlind(d,'verify','',6000,faults);
 const result=finishBlind(d,6000,faults,'Terraform模擬','ローカル模擬（Terraform未実行）');
 assert(result.pass);assert.equal(result.blind.diagnosisSeconds,2);assert.equal(result.blind.recoverySeconds,5);attempts.push(result);
}
assert.equal(startBlind([],1000,()=>0,[faults[0].id],faults).caseId,faults[1].id);
assert.equal(startBlind(attempts,1000,()=>0,[],faults).first,false);
const real={type:'Terraform実技',topic:'Terraform Lab 1',terraformLab:1,date:'2026-12-27',answer:'synthetic CLI output',reason:'synthetic reason',restore:'synthetic test',postmortem:'synthetic cleanup',pass:true,environment:'ローカルCLI（本人申告）',seconds:20,hints:0};
const data={attempts:[...attempts,real],notes:{},terraformSeen:faults.map(x=>x.id)};
assert(validateAWS(data));
assert.throws(()=>validateAWS({...data,attempts:[{...attempts[0],seconds:99}]}));
assert.throws(()=>validateAWS({...data,attempts:[{...real,environment:'構文検証のみ（本人申告）'}]}));
assert.throws(()=>validateAWS({...data,terraformSeen:['bad']}));
const host={records:[]};mergeAWSBackup(host,data);mergeAWSBackup(host,data);
assert.equal(host.records.length,6);assert.equal(awsSummary(host).count,0);assert.equal(awsSummary(host).terraform,6);
assert.match(awsIncident(host.records[0]),/模擬操作ログ/);
assert(host.records.some(r=>r.mode==='Terraform実技（自己申告）'));
console.log('PASS: Terraform curriculum, blind grade replay, history exposure, self-report constraints, dedup and NW/AWS stats separation');
