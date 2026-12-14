import {variantFor,variantCauseMatches,vlanVariantObservation,selectIncidentVariant,vlanVariants,trunkVariants,relayVariants,ospfVariants,variantTopology,variantHelp} from './dist/incident-variants.js';
import {createDiagnostics,validateDiagnostics,mergeDiagnostics} from './dist/diagnostics.js';
import {createAWS} from './dist/aws.js';
import {ensureAWS,validateAWS} from './dist/aws-model.js';
import {createPractice} from './dist/practice.js';
import {practiceLabs} from './dist/practice-data.js';
import os from 'node:os';import path from 'node:path';import fs from 'node:fs';import assert from 'node:assert/strict';
const data=JSON.parse(fs.readFileSync('dist/scenarios.json'));
const dummy={style:{},classList:{toggle(){}},addEventListener(){},scrollTo(){},focus(){},click(){},showModal(){},close(){}};
const doc={querySelector:()=>({...dummy}),querySelectorAll:()=>[],createElement:()=>({...dummy})};let zipBlob;
const source=fs.readFileSync('dist/app.js','utf8').replace(/^import .*;$/gm,'');
const api=await new (Object.getPrototypeOf(async function(){}).constructor)('fetch','document','localStorage','location','window','setInterval','setTimeout','URL','createPractice','practiceLabs','createAWS','ensureAWS','validateAWS','createDiagnostics','validateDiagnostics','mergeDiagnostics','variantFor','variantCauseMatches','vlanVariantObservation','selectIncidentVariant','variantTopology','variantHelp',source+'\nreturn {normalize,includesConfig,extraUnsafe,causeMatches,newDraft,validate,zip,readme,summary,readiness,nextAction,safeURL,proofText,state,practice,exportfiles,careerBackup};')(
 async()=>({json:async()=>data}),doc,{getItem:()=>null,setItem(){}},{hash:''},{scrollTo(){}},()=>{},()=>{},Object.assign(class extends URL {},{createObjectURL:b=>{zipBlob=b;return 'blob:test'},revokeObjectURL(){}}),createPractice,practiceLabs,createAWS,ensureAWS,validateAWS,createDiagnostics,validateDiagnostics,mergeDiagnostics,variantFor,variantCauseMatches,vlanVariantObservation,selectIncidentVariant,variantTopology,variantHelp);
for(const l of data){assert(api.includesConfig(l.fix,l.fix));assert(!api.extraUnsafe(l.fix,l.fix));assert(api.extraUnsafe(l.fix+'\nshutdown\nno ip routing',l.fix));assert(api.causeMatches(l.cause,l.id),'cause '+l.id);assert(!api.causeMatches('問題がありました。直しました。',l.id));const d=api.newDraft(l);assert(api.validate(d,l).length>=7);Object.assign(d,{commands:[{command:l.cmd,restored:false},{command:l.cmd,restored:true},{command:'test connectivity',restored:true,time:new Date().toISOString()}],applied:true,cause:l.cause,steps:'事前保存した正常値に復旧し影響範囲を確認する。',evidence:'復旧後のshow出力と端末間の疎通を全て確認した。',rolled:true,rolledAt:Date.now()-1000,rollbackCondition:'復旧確認でNGなら正常設定へ切り戻す。',checks:l.tests.map((_,i)=>i)});assert.equal(api.validate(d,l).length,0,'valid '+l.id);d.mode='Packet Tracer実測';assert(api.validate(d,l).length>0,'PT evidence guard');}
assert(api.summary().includes('実施済みの成果はまだありません'));
api.zip({'README.md':api.readme(),'evidence/日本語.txt':'模擬ログ / test'});fs.writeFileSync(path.join(os.tmpdir(),'netlab-verify-export.zip'),Buffer.from(await zipBlob.arrayBuffer()));
console.log('PASS: all 10 scenario Config/cause/validation paths; empty record guards; PT evidence guards; ZIP creation');

assert.equal(api.safeURL('javascript:alert(1)'),null);
const record={...api.newDraft(data[0]),title:data[0].title,cat:data[0].cat,passed:true,finished:new Date().toISOString(),seconds:120,checks:[],mode:'Packet Tracer実測',ptEvidence:'show ip ospf neighbor: FULL',portfolio:{github:'https://github.com/test/network-lab-starter',links:'https://example.com/show.txt',readme:'説明',interview:'面接'}};
api.state.records.push(record);assert.equal(api.readiness(record),6);assert(api.proofText(record).includes('面接'));record.portfolio.github='javascript:alert(1)';assert.equal(api.readiness(record),5);assert.equal(api.nextAction().r.id,record.id);console.log('PASS: evidence readiness, URL validation, next action and output');

const sample={id:'test-import',date:'2026-11-15T01:00:00Z',lab:1,checks:Array(6).fill(true),initial:'INITIAL_STATE',config:'CONFIG',normal:'SHOW_OUTPUT',symptom:'SYMPTOM',cause:'CAUSE',recovery:'RECOVERY',rollback:'ROLLBACK',evidence:'EVIDENCE',unresolved:'',weakness:'WEAKNESS',seconds:60,hints:0,tests:practiceLabs[0].tests.map(()=>({result:'PASS',actual:'ACTUAL'}))};
api.practice.mergeBackup({drafts:{},attempts:[sample]});const shared=api.state.records.find(r=>r.labId==='PT-01');assert(api.proofText(shared).includes('INITIAL_STATE'));assert(api.proofText(shared).includes('WEAKNESS'));assert(api.proofText(shared).includes('ACTUAL'));const exported=api.exportfiles();assert(Object.values(exported).some(t=>typeof t==='string'&&t.includes('INITIAL_STATE')));assert(api.readme().includes('PT-01'));console.log('PASS: imported practice -> shared history -> portfolio text -> README -> ZIP files');



const career=api.careerBackup();assert.equal(career.schema,1);assert.equal(career.items.length,api.state.records.filter(r=>!r.aws).length);assert(career.items.every(i=>i.state==='本人申告'&&i.explain===false&&i.reproduce===false));assert.deepEqual(JSON.parse(api.exportfiles()['career-desk/folio-backup.json']).items,career.items);
console.log('PASS: NETLAB to Career Desk export preserves self-reported status and keeps AWS separate');
for(const [baseId,variants] of [['INC-04',vlanVariants],['INC-05',trunkVariants],['INC-07',relayVariants],['INC-01',ospfVariants]])for(const variant of variants){
 const l=variantFor(data.find(x=>x.id===baseId),variant.id);
 const d=api.newDraft(l,true);
 Object.assign(d,{variantId:variant.id,commands:[{command:l.cmd,restored:false},{command:l.cmd,restored:true},{command:'test connectivity',restored:true,time:new Date().toISOString()}],applied:true,cause:l.cause,steps:'事前保存した正常値に復旧し影響範囲を確認する。',evidence:'復旧後のshow出力と端末間の疎通を全て確認した。',rolled:true,rolledAt:Date.now()-1000,rollbackCondition:'復旧確認でNGなら正常設定へ切り戻す。',checks:l.tests.map((_,i)=>i)});
 assert.equal(api.validate(d,l).length,0);
 if(baseId!=='INC-01'||variant.port!==2)assert(!api.includesConfig(data.find(x=>x.id===baseId).fix,l.fix));
 assert(api.proofText({...d,title:l.title,seconds:100,passed:true}).includes(l.symptom));
}
console.log('PASS: variable VLAN, Trunk, DHCP Relay and OSPF app validation and export');
export {api};
