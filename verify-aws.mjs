import assert from 'node:assert/strict';
import {mergeAWSBackup,ensureAWS,syncAWSRecords,awsSummary,awsIncident,validateAWS,startAWSBlind,awsBlindView,awsBlindAction,finishAWSBlind} from './dist/aws-model.js';
import {topics,questions,fields} from './dist/aws-data.js';
const original={id:'original-network',labId:'INC-01',passed:true};const host={records:[original],drafts:{keep:{value:'KEEP'}},practiceDrafts:{1:{value:'KEEP'}}};
const a={topic:'Concurrency',type:'30秒説明',date:'2026-11-20',answer:'同時処理数',reason:'流量と時間',pass:true,seconds:20,hints:0,evidence:'https://example.com/evidence'};
const b={...a,topic:'RDS',type:'Restore Test',rto:'5',rpo:'1',restore:'隔離環境の復元と件数比較',environment:'検証用',weakness:'整合性',pass:false};
const data={attempts:[a,b],notes:{Lambda:['旧版手順']},queue:4,drQueue:5};
mergeAWSBackup(host,data);assert.equal(host.records.length,3);assert.equal(host.records[0],original);assert.equal(host.aws.queue,4);assert.equal(host.aws.drQueue,5);const firstId=host.aws.attempts[0].id;
mergeAWSBackup(host,JSON.parse(JSON.stringify(data)));assert.equal(host.records.length,3);assert.equal(host.aws.attempts.length,2);assert.equal(host.aws.attempts[0].id,firstId);
host.records[1].portfolio={readme:'KEEP',attachments:[],links:'KEEP'};syncAWSRecords(host);assert.equal(host.records[1].portfolio.readme,'KEEP');
host.aws.notes.Lambda=['NETLAB edited'];mergeAWSBackup(host,data);assert.deepEqual(host.aws.notes.Lambda,['NETLAB edited']);assert.deepEqual(host.aws.notes['Lambda（旧AWS取込）'],['旧版手順']);mergeAWSBackup(host,data);assert.equal(Object.keys(host.aws.notes).length,2);
const before=JSON.stringify(host);assert.throws(()=>mergeAWSBackup(host,{attempts:[{...a,seconds:-1}],notes:{}}));assert.equal(JSON.stringify(host),before);assert.throws(()=>validateAWS(JSON.parse('{"attempts":[],"notes":{"__proto__":[]}}')));
const cloned=JSON.parse(JSON.stringify(host));syncAWSRecords(cloned);assert.equal(cloned.records.length,3);assert.equal(cloned.drafts.keep.value,'KEEP');assert.equal(cloned.practiceDrafts[1].value,'KEEP');assert(awsIncident(cloned.records.find(r=>r.aws?.type==='Restore Test')).includes('RTO: 5分'));
const mastered={records:[],aws:{attempts:[0,1,2].map(i=>({...a,id:String(i),date:'2026-11-'+(18+i)})),notes:{}}};assert.equal(awsSummary(mastered).mastered,1);assert.equal(awsSummary(host).restore,1);assert.equal(questions.length,12);assert.equal(topics.length,9);assert.equal(fields.length,18);
console.log('PASS: AWS native history; legacy import; repeated import dedup; conflicting notes preserved; atomic invalid import; full backup round trip; portfolio preservation; mastery; original NW data intact');

const attempts=[];for(let i=0;i<3;i++){
 const d=startAWSBlind(attempts,1000,()=>0),v=awsBlindView(d);assert.equal(v.observation,null);
 assert(!awsBlindAction(d,'diagnose',d.order.indexOf(0),1100));assert.equal(finishAWSBlind(d,1100),null);
 assert(awsBlindAction(d,'observe',undefined,2000));assert(awsBlindAction(d,'diagnose',d.order.indexOf(0),3000));assert(!awsBlindAction(d,'diagnose',0,4000));
 assert(awsBlindAction(d,'fix',d.repair.indexOf(1),4000));assert(awsBlindAction(d,'check',undefined,5000));let a=finishAWSBlind(d,5000);assert(!a.pass);assert.equal(a.blind.recoverySeconds,null);
 assert(awsBlindAction(d,'fix',d.repair.indexOf(0),6000));assert(awsBlindAction(d,'check',undefined,7000));a=finishAWSBlind(d,8000);assert(a.pass);assert.equal(a.blind.diagnosisSeconds,2);assert.equal(a.blind.recoverySeconds,6);assert(a.blind.first);attempts.push(a);
}
assert.equal(startAWSBlind(attempts,1000,()=>0).first,false);
const bad=startAWSBlind([],1000,()=>0);awsBlindAction(bad,'observe',undefined,2000);awsBlindAction(bad,'diagnose',bad.order.indexOf(1),3000);awsBlindAction(bad,'fix',bad.repair.indexOf(0),4000);awsBlindAction(bad,'check',undefined,5000);assert.equal(finishAWSBlind(bad,6000).pass,false);assert.equal(finishAWSBlind(bad,6000).blind.diagnosisSeconds,null);
const h={records:[]};mergeAWSBackup(h,{attempts,notes:{}});assert(h.records.every(r=>r.mode==='AWS模擬障害（自動採点）'));assert.equal(h.records.length,3);
console.log('PASS: three AWS offline cases, wrong repair, wrong cause, incomplete, fresh/repeat, backup');

const genuine=attempts[0];for(const mutation of [a=>a.blind.events.reverse(),a=>a.blind.events=[],a=>a.blind.diagnosisSeconds=0,a=>a.pass=false,a=>a.blind.events[0].detail='made-up']){const forged=structuredClone(genuine);mutation(forged);assert.throws(()=>validateAWS({attempts:[forged],notes:{}}));}console.log('PASS: invalid imported AWS evidence rejected by event replay');

const exposed=startAWSBlind([],1000,()=>0);assert.notEqual(startAWSBlind([],1000,()=>0,[exposed.caseId]).caseId,exposed.caseId);const seenHost={records:[]};mergeAWSBackup(seenHost,{attempts:[],notes:{},blindSeen:[exposed.caseId]});assert.deepEqual(seenHost.aws.blindSeen,[exposed.caseId]);assert.throws(()=>validateAWS({attempts:[],notes:{},blindSeen:['invalid']}));console.log('PASS: abandoned AWS exposure is not a result or a fresh case');
