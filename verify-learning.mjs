import assert from 'node:assert/strict';
import {topics,question,grade,nextVariant,result,nextReview,comparison,emptyLearning,mergeLearning,validateLearning} from './dist/learning-model.js';
for(let t=0;t<topics.length;t++)for(let v=0;v<200;v++){const q=question(t,v);assert.equal(q.fields.length,2);assert(grade(q,q.answers).every(Boolean));assert(!grade(q,['','']).some(Boolean));}
const a=(id,topic,variant,mode,date,hint=false)=>({id,topic,variant,mode,date,hint,seconds:10,answers:question(topic,variant).answers});
const day='2026-12-01T00:00:00Z',x=a('a',0,0,'baseline',day),y=a('b',0,1,'post',day);
assert.equal(nextVariant([x],0,()=>0),1);assert.equal(nextVariant(Array.from({length:200},(_,i)=>({topic:0,variant:i})),0),null);
assert.equal(comparison([x]).n,0);assert.deepEqual([comparison([x,y]).before,comparison([x,y]).after],[100,100]);
assert.equal(result({...x,hint:true}),false);
const p=a('p',0,2,'practice',day),r=a('r',0,3,'review','2026-12-02T00:00:00Z'),s=a('s',0,4,'review','2026-12-09T00:00:00Z');
assert.equal(nextReview([p],0),Date.parse('2026-12-02T00:00:00Z'));assert.equal(nextReview([p,r],0),Date.parse('2026-12-09T00:00:00Z'));assert.equal(nextReview([p,r,s],0),Date.parse('2027-01-08T00:00:00Z'));assert.equal(nextReview([p,r,{...s,hint:true}],0),Date.parse('2026-12-10T00:00:00Z'));
const v={schema:1,attempts:[x]};assert.equal(mergeLearning(v,v).attempts.length,1);assert.equal(mergeLearning(emptyLearning(),v).attempts.length,1);assert.throws(()=>mergeLearning(v,{schema:1,attempts:[{...x,hint:true}]}));assert.throws(()=>validateLearning({schema:1,attempts:[{...x,variant:999}]}));
console.log('PASS: 1000 parameterized questions, grading, unseen selection, paired comparison, review schedule and backup merge');

import {buildQuestion,gradeBuild,buildSolution} from './dist/learning-build-model.js';
for(let t=0;t<2;t++)for(let v=0;v<200;v++){const q=buildQuestion(t,v),s=buildSolution(q);assert(gradeBuild(q,s).passed);assert(!gradeBuild(q,'').passed);assert(!gradeBuild(q,s.replace('no shutdown','shutdown')).passed);assert(!gradeBuild(q,s+'\nshutdown').passed);assert(!gradeBuild(q,s.replace('exit\n','')).passed);assert(gradeBuild(q,s.replaceAll('interface gi','int GigabitEthernet').replaceAll('no shutdown','no shut')).passed);}
const bq=buildQuestion(0,0),bs=buildSolution(bq);assert(gradeBuild(bq,bs.replace('allowed vlan 10,11','allowed vlan 11,10')).passed);assert(!gradeBuild(bq,bs.replace('allowed vlan 10,11','allowed vlan 10')).passed);
const ba={id:'build-1',topic:0,variant:0,config:bs,hint:false,date:day};const bv={schema:1,attempts:[],buildAttempts:[ba]};assert.equal(mergeLearning(emptyLearning(),bv).buildAttempts.length,1);assert.equal(mergeLearning(bv,bv).buildAttempts.length,1);assert.throws(()=>mergeLearning(bv,{...bv,buildAttempts:[{...ba,config:''}]}));
console.log('PASS: 400 multi-line build variants, missing/unsafe/wrong-context rejection, aliases, exact VLAN list, build backup');

import {scenario,connectivity,observe,gradeCompound,evaluateFix,nextCompound,variantCount} from './dist/learning-compound-model.js';
const pairs=new Set();
for(let i=0;i<variantCount;i++){const q=scenario(i);pairs.add(q.pair.join(','));assert.equal(q.pair.length,2);assert(!connectivity(q).dhcp);assert(connectivity(q).management);const actions=q.pair.map(k=>q.fixes[k]);const a={id:'compound-'+i,variant:i,hint:false,diagnosed:q.pair,actions,observed:q.pair,retests:['local','remote','dhcp','management'],date:day,seconds:50};assert(gradeCompound(q,a).independent);assert(!gradeCompound(q,{...a,actions:actions.slice(0,1)}).passed);assert(!gradeCompound(q,{...a,actions:[...actions,actions[0]]}).passed);assert(!gradeCompound(q,{...a,observed:[]}).passed);assert(!gradeCompound(q,{...a,retests:[]}).passed);assert(!gradeCompound(q,{...a,diagnosed:[]}).passed);assert(!gradeCompound(q,{...a,hint:true}).independent);assert(!connectivity(q,[q.pair[0]]).dhcp);assert(Object.values(connectivity(q,q.pair)).every(Boolean));for(const k of q.pair)assert.notEqual(observe(q,k),observe(q,k,q.pair));assert.equal(evaluateFix(q,'SW1','global','shutdown'),null);}
assert.equal(pairs.size,6);assert.equal(nextCompound([{variant:0}],()=>0),1);assert.equal(nextCompound(Array.from({length:variantCount},(_,i)=>({variant:i}))),null);
const cq=scenario(0),ca={id:'c',variant:0,hint:false,diagnosed:cq.pair,actions:cq.pair.map(k=>cq.fixes[k]),observed:cq.pair,retests:['local','remote','dhcp','management'],date:day,seconds:10},cv={schema:1,attempts:[],compoundAttempts:[ca]};assert.equal(mergeLearning(cv,cv).compoundAttempts.length,1);assert.equal(mergeLearning(emptyLearning(),cv).compoundAttempts.length,1);assert.throws(()=>mergeLearning(cv,{...cv,compoundAttempts:[{...ca,hint:true}]}));assert.throws(()=>validateLearning({...cv,compoundAttempts:[{...ca,variant:999}]}));
console.log('PASS: 240 compound variants, six fault pairs, partial repair, regression, observations, unsafe changes and backup');

import {buildTopics} from './dist/learning-build-model.js';
assert.equal(buildTopics.length,6);
for(let t=2;t<buildTopics.length;t++)for(let v=0;v<200;v++){
 const q=buildQuestion(t,v),s=buildSolution(q);
 assert(gradeBuild(q,s).passed,'advanced '+t+'/'+v);
 assert(!gradeBuild(q,'').passed);
 assert(!gradeBuild(q,s+'\nshutdown').passed);
 for(const cmd of [...Object.values(q.sections).flat(),...q.global]){
  const lines=s.split('\n'),idx=lines.findIndex(x=>x.trim()===cmd);assert(idx>=0);
  lines.splice(idx,1);assert(!gradeBuild(q,lines.join('\n')).passed,'missing '+cmd);
 }
 if(t===3){
  const acl=q.ordered[0],rules=q.sections[acl],a=s.replace(' '+rules[0]+'\n '+rules[1],' '+rules[1]+'\n '+rules[0]);
  assert(!gradeBuild(q,a).passed,'ACL order');
  assert(!gradeBuild(q,s.replace(' in\n',' out\n')).passed);
  assert(!gradeBuild(q,s.replace(acl,acl.toUpperCase())).passed);
 }
 if(t===2)assert(!gradeBuild(q,s.replace(' area 0',' area 1')).passed);
 if(t===4)assert(!gradeBuild(q,s.replace('ip nat inside\n','ip nat outside\n')).passed);
 if(t===5)assert(!gradeBuild(q,s.replace('default-router','dns-server')).passed);
 const attempt={id:'advanced-'+t+'-'+v,topic:t,variant:v,config:s,hint:false,date:day};
 assert.equal(mergeLearning(emptyLearning(),{schema:1,attempts:[],buildAttempts:[attempt]}).buildAttempts[0].topic,t);
}
assert.throws(()=>buildQuestion(6,0));
assert.throws(()=>validateLearning({schema:1,attempts:[],buildAttempts:[{...ba,topic:6}]}));
console.log('PASS: 800 advanced build variants, required commands, ACL rule order/direction, OSPF area, NAT roles, DHCP settings, legacy history');

import {topologyCount,topologyQuestion,gradeTopology,topologySolutions,nextTopology} from './dist/learning-topology-model.js';
const families=new Set();
for(let id=0;id<topologyCount;id++){
 const q=topologyQuestion(id),s=topologySolutions(q);families.add(q.family);
 assert(gradeTopology(q,s).passed);assert(!gradeTopology(q,{}).passed);
 const addresses=[...q.lans.map(l=>l.gateway),...q.lans.map(l=>l.host),...q.links.flatMap(l=>[l.aip,l.bip])];assert.equal(new Set(addresses).size,addresses.length);
 const ports=q.links.flatMap(l=>[l.a+'/'+l.ap,l.b+'/'+l.bp]);assert.equal(new Set(ports).size,ports.length);
 for(const n of q.names){assert(!gradeTopology(q,{...s,[n]:''}).passed);assert(!gradeTopology(q,{...s,[n]:s[n].replace(' area 0',' area 1')}).passed);}
 assert(!gradeTopology(q,{...s,R9:'end'}).passed);
 const a={id:'topology-'+id,variant:id,hint:false,configs:s,date:day,seconds:20};assert.equal(mergeLearning(emptyLearning(),{schema:1,attempts:[],topologyAttempts:[a]}).topologyAttempts.length,1);
}
assert.equal(families.size,3);assert.equal(nextTopology([{variant:0}],()=>0),1);assert.equal(nextTopology(Array.from({length:topologyCount},(_,i)=>({variant:i}))),null);
const tq=topologyQuestion(2),ta={id:'topo',variant:2,hint:false,configs:topologySolutions(tq),date:day,seconds:10},tv={schema:1,attempts:[],topologyAttempts:[ta]};
assert.equal(mergeLearning(tv,tv).topologyAttempts.length,1);assert.throws(()=>mergeLearning(tv,{...tv,topologyAttempts:[{...ta,hint:true}]}));assert.throws(()=>validateLearning({...tv,topologyAttempts:[{...ta,configs:{}}]}));
console.log('PASS: 120 topology variants, three graph families, all-device checks, address/port uniqueness, wrong area, history');

import {classify,analyzeLearning,recommendLearning} from './dist/learning-adaptive-model.js';
const blank={schema:1,attempts:[]},rows=analyzeLearning(blank,Date.parse(day));assert.equal(rows.length,13);assert(rows.every(r=>r.rate===null&&r.n===0));assert(recommendLearning(blank));
const weak={...x,answers:['wrong','wrong'],hint:true};assert.equal(classify('knowledge',weak).errors.length,3);
const weakData={schema:1,attempts:[weak]};const w=analyzeLearning(weakData,Date.parse(day)).find(r=>r.kind==='knowledge'&&r.topic===weak.topic);assert.equal(w.rate,0);assert.equal(w.remaining,199);
const correctData={schema:1,attempts:[x]};assert.equal(analyzeLearning(correctData,Date.parse(day)).find(r=>r.kind==='knowledge'&&r.topic===0).rate,100);
assert(classify('build',{...ba,config:''}).errors.length>0);assert(classify('compound',{...ca,retests:[]}).errors.includes('回帰試験不足'));assert(classify('topology',{...ta,configs:{}}).errors.length>0);
const overdue=analyzeLearning({schema:1,attempts:[p]},Date.parse('2026-12-03T00:00:00Z')).find(r=>r.kind==='knowledge'&&r.topic===0);assert(overdue.overdue);assert.equal(overdue.reason,'復習期限到来');
const exhausted={schema:1,attempts:Array.from({length:200},(_,i)=>({...x,id:'ex-'+i,variant:i}))};assert.equal(analyzeLearning(exhausted).find(r=>r.kind==='knowledge'&&r.topic===0).remaining,0);assert.notEqual(recommendLearning(exhausted).priority,-1);
const snapshot=JSON.stringify(weakData);analyzeLearning(weakData);assert.equal(JSON.stringify(weakData),snapshot);
console.log('PASS: adaptive 13-domain analysis, observed error groups, unmeasured vs failed, due reviews, exhaustion and immutability');

import {retention,knowledgeHints,buildHints,revealHint,shownHints} from './dist/learning-retention-model.js';
const anchor=a('ret0',0,0,'practice','2026-10-01T00:00:00Z');
const day1=a('ret1',0,1,'review','2026-10-02T00:00:00Z');
const day7=a('ret7',0,2,'review','2026-10-09T00:00:00Z');
const day30=a('ret30',0,3,'review','2026-11-08T00:00:00Z',true);
const ret=retention([day30,day7,anchor,day1],Date.parse(day));assert.deepEqual(ret.totals.map(t=>[t.n,t.rate]),[[1,100],[1,100],[1,0]]);
assert(retention([],Date.parse(day)).totals.every(t=>t.rate===null));
assert(retention([anchor,{...day1,date:'2026-10-01T23:59:00Z'}],Date.parse(day)).totals.every(t=>t.n===0));
assert(retention([anchor,{...day1,variant:0}],Date.parse(day)).totals.every(t=>t.n===0));
assert(retention([{...anchor,hint:true},day1],Date.parse(day)).totals.every(t=>t.n===0));
assert(retention([anchor,day1],Date.parse('2026-10-01T12:00:00Z')).totals.every(t=>t.n===0));
const kh=knowledgeHints(question(0,0),0),hs={hint:false};assert.equal(shownHints(hs,kh),'');assert.equal(revealHint(hs,kh),kh[0]);assert(hs.hint);assert.equal(revealHint(hs,kh),kh.slice(0,2).join('\n'));assert.equal(revealHint(hs,kh),kh.join('\n'));assert.equal(revealHint(hs,kh),kh.join('\n'));assert.equal(hs.hintLevel,3);assert.equal(buildHints(buildQuestion(2,0)).length,3);
console.log('PASS: delayed retention buckets, unseen reviews, successful anchors, no same-day or future samples, progressive hints');

// Incomplete commands must never throw or be accepted.
const malformedACL=buildQuestion(3,0);for(const line of ['ip access-list extended','ip access-group','ip access-list extended   ','ip access-group in','ip access-group WEB in']){assert.equal(gradeBuild(malformedACL,line).passed,false);}

// Audit v2: a repair cannot substitute for pre-change observation; only final successful tests count.
const auditEvents=[...cq.pair.map(key=>({type:'observe',key})),...ca.actions.map((_,index)=>({type:'apply',index})),...ca.retests.map(key=>({type:'retest',key}))];
const audited={...ca,auditVersion:2,events:auditEvents};
assert(gradeCompound(cq,audited).independent);
assert(!gradeCompound(cq,{...audited,events:[...auditEvents.filter(e=>e.type==='apply'),...auditEvents.filter(e=>e.type==='observe'),...auditEvents.filter(e=>e.type==='retest')]}).passed);
assert(!gradeCompound(cq,{...audited,events:[...auditEvents.filter(e=>e.type!=='apply'),...auditEvents.filter(e=>e.type==='apply')]}).passed);
assert(!gradeCompound(cq,{...audited,events:auditEvents.filter(e=>e.type!=='apply')}).passed);
assert(gradeCompound(cq,ca).independent); // legacy scoring stays compatible
assert.throws(()=>validateLearning({schema:1,attempts:[],compoundAttempts:[{...audited,events:[{type:'apply',index:99}]}]}));
import {remainingKnowledge} from './dist/learning-model.js';
assert.equal(remainingKnowledge([],1).length,100);
assert.equal(remainingKnowledge([{topic:1,variant:4}],1).length,99);
assert.equal(nextVariant([{topic:1,variant:4}],1,()=>0),1);
assert.equal(analyzeLearning(emptyLearning()).find(r=>r.kind==='knowledge'&&r.topic===1).remaining,100);
const tr1=a('tr1',1,0,'practice','2026-10-01T00:00:00Z'),tr2=a('tr2',1,4,'review','2026-11-01T00:00:00Z');
assert(retention([tr1,tr2],Date.parse(day)).totals.every(t=>t.n===0));
console.log('PASS: versioned diagnostic event chronology, legacy score compatibility, unique knowledge prompts and retention');

for(const t of [1,3]){const qs=Array.from({length:96},(_,i)=>question(t,200+i));assert.equal(new Set(qs.map(q=>q.prompt)).size,96);for(const q of qs){assert(grade(q,q.answers).every(Boolean));assert(!grade(q,['','']).some(Boolean));}assert.throws(()=>question(t,296));}
assert.equal(question(3,224).answers[0],'sw-b');assert.equal(question(3,272).answers[0],'sw-b');assert.equal(question(3,248).answers[0],'sw-a');
assert.equal(nextReview([p,{...r,mode:'practice',date:day},{...s,mode:'practice',date:day}],0),Date.parse('2026-12-02T00:00:00Z'));
assert.equal(nextReview([p,{...r,date:'2026-12-01T12:00:00Z'}],0),Date.parse('2026-12-02T00:00:00Z'));
assert.equal(mergeLearning(emptyLearning(),{schema:1,attempts:[a('new-vlan',1,295,'practice',day)]}).attempts.length,1);
console.log('PASS: 192 new VLAN/STP variants, preserved legacy IDs, elapsed review schedule');
// Audit v2: observation must precede each individual repair, not merely submission.
for(let i=0;i<variantCount;i++){
 const q=scenario(i),actions=q.pair.map(k=>q.fixes[k]),retests=['local','remote','dhcp','management'];
 const a={auditVersion:2,diagnosed:q.pair,observed:q.pair,actions,retests,hint:false};
 const tail=retests.map(key=>({type:'retest',key}));
 const valid=[...q.pair.flatMap((key,index)=>[{type:'observe',key},{type:'apply',index}]),...tail];
 assert(gradeCompound(q,{...a,events:valid}).passed);
 const late=[{type:'apply',index:0},{type:'observe',key:q.pair[0]},{type:'observe',key:q.pair[1]},{type:'apply',index:1},...tail];
 assert(!gradeCompound(q,{...a,events:late}).passed);
 const early=[...q.pair.map(key=>({type:'observe',key})),...tail,{type:'apply',index:0},{type:'apply',index:1}];
 assert(!gradeCompound(q,{...a,events:early}).passed);
}
console.log('PASS: per-fault observation-before-repair and post-change regression across 240 compound cases');
