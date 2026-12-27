import assert from 'node:assert/strict';
import {milestone,timingSummary} from './dist/assessment-model.js';
import {cases,startBlind,stepBlind,finishBlind} from './dist/aws-blind.js';
import {validateAWS,syncAWSRecords,mergeAWSBackup} from './dist/aws-model.js';
const d={start:1000};
assert.deepEqual(timingSummary(d),{diagnosisSeconds:null,recoverySeconds:null});
milestone(d,'diagnosis',false,2000);milestone(d,'diagnosis',true,3000);d.applied=true;
milestone(d,'diagnosis',true,4000);milestone(d,'recovery',true,5000);milestone(d,'recovery',true,9000);
assert.deepEqual(timingSummary(d),{diagnosisSeconds:2,recoverySeconds:4});
assert.equal(d.events.length,5);
for(let i=0;i<cases.length;i++){
 const c=cases[i],s=startBlind([],1000,()=>i/cases.length);
 assert.equal(s.caseId,c.id);
 assert.throws(()=>stepBlind(s,'repair',c.fix,2000));
 assert.throws(()=>finishBlind(s));
 stepBlind(s,'observe','',2000);stepBlind(s,'diagnose',c.cause,3000);
 assert.throws(()=>stepBlind(s,'diagnose',c.cause,4000));
 stepBlind(s,'repair',c.fix,4000);stepBlind(s,'verify','',6000);
 const r=finishBlind(s,6000);assert.equal(r.pass,true);assert.equal(r.blind.diagnosisSeconds,2);assert.equal(r.blind.recoverySeconds,5);
 r.id='test'+i;const host={records:[],aws:{attempts:[r],notes:{}}};validateAWS(host.aws);syncAWSRecords(host);
 assert.match(host.records[0].mode,/模擬/);assert.equal(host.records[0].aws.blind.events.length,4);
 const bad=startBlind([],1000,()=>i/cases.length),wrong=cases[(i+1)%cases.length];
 stepBlind(bad,'observe','',2000);stepBlind(bad,'diagnose',wrong.cause,3000);stepBlind(bad,'repair',wrong.fix,4000);stepBlind(bad,'verify','',5000);
 const b=finishBlind(bad,5000);assert.equal(b.pass,false);assert.equal(b.blind.recoverySeconds,null);assert.equal(b.blind.diagnosisSeconds,null);
}
const seen=cases.map(c=>({type:'障害模擬',blind:{caseId:c.id}}));assert.equal(startBlind(seen,1000,()=>0).first,false);
assert.notEqual(startBlind(seen.slice(0,1),1000,()=>0).caseId,cases[0].id);
console.log('Timing and AWS blind model checks passed (synthetic data only)');

const trial=startBlind([],1000,()=>0),first=cases[0];stepBlind(trial,'observe','',2000);stepBlind(trial,'diagnose',first.cause,3000);stepBlind(trial,'repair',first.fix,4000);stepBlind(trial,'verify','',5000);
const valid=finishBlind(trial,6000);
for(const mutate of [a=>a.pass=false,a=>a.blind.diagnosisSeconds=0,a=>a.blind.events[0].output='invented',a=>a.blind.events[2].value='invented',a=>a.blind.events.reverse(),a=>a.seconds=99]){const a=structuredClone(valid);mutate(a);assert.throws(()=>validateAWS({attempts:[a],notes:{}}))}
assert.notEqual(startBlind([],1000,()=>0,[first.id]).caseId,first.id);
const h={records:[]};mergeAWSBackup(h,{attempts:[],notes:{},blindSeen:[first.id]});assert.deepEqual(h.aws.blindSeen,[first.id]);assert.equal(h.records.length,0);
assert.throws(()=>validateAWS({attempts:[],notes:{},blindSeen:['fake']}));
console.log('PASS: imported AWS grades replayed; abandoned exposure saved without performance');
