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
