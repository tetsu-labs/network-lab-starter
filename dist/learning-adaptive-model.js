import {topics,question,grade,nextReview,remainingKnowledge} from './learning-model.js';
import {buildTopics,buildQuestion,gradeBuild} from './learning-build-model.js';
import {scenario,gradeCompound,variantCount} from './learning-compound-model.js';
import {topologyQuestion,gradeTopology,topologyCount} from './learning-topology-model.js';
const definitions=[...topics.map((name,topic)=>({kind:'knowledge',topic,name,limit:200})),...buildTopics.map((name,topic)=>({kind:'build',topic,name,limit:200})),{kind:'compound',topic:0,name:'複合障害',limit:variantCount},{kind:'topology',topic:0,name:'統合構築',limit:topologyCount}];
const groups={knowledge:'attempts',build:'buildAttempts',compound:'compoundAttempts',topology:'topologyAttempts'};
export function classify(kind,a){
 const errors=new Set();let correct=false;
 if(kind==='knowledge'){const q=question(a.topic,a.variant),marks=grade(q,a.answers);correct=marks.every(Boolean);marks.forEach((ok,i)=>{if(!ok)errors.add('回答欄: '+q.fields[i]);});}
 else if(kind==='build'||kind==='topology'){
 const gs=kind==='build'?[gradeBuild(buildQuestion(a.topic,a.variant),a.config)]:Object.values(gradeTopology(topologyQuestion(a.variant),a.configs).results);
 correct=gs.every(g=>g.passed);
 for(const g of gs){
 for(const c of g.checks.filter(c=>!c.ok)){
 const l=c.label;
 if(/rule order/.test(l))errors.add('ACLルール順序');
 else if(/router-id|network .* area|passive-interface|router ospf/.test(l))errors.add('OSPF設定');
 else if(/ip nat|access-list .* permit/.test(l))errors.add('NAT・変換対象');
 else if(/ip dhcp|default-router|dns-server/.test(l))errors.add('DHCP設定');
 else if(/ip address|ip route/.test(l))errors.add('IP・経路設定');
 else if(/switchport|vlan /.test(l))errors.add('VLAN・Trunk設定');
 else if(/access-group|access-list|deny |permit /.test(l))errors.add('ACL設定');
 else if(/no shutdown/.test(l))errors.add('ポート有効化');
 else errors.add('設定コンテキスト・必須項目');
 }
 if(g.errors.length)errors.add('未対応・要件外コマンド');
 }
 if(kind==='topology'&&!gradeTopology(topologyQuestion(a.variant),a.configs).passed){correct=false;if(!errors.size)errors.add('機器間構成要件');}
 }else if(kind==='compound'){
 const g=gradeCompound(scenario(a.variant),a);correct=g.passed;
 if(!g.diagnosed)errors.add('原因特定');if(!g.observed)errors.add('観測不足');if(g.fixed.length!==2)errors.add('復旧設定不足');if(g.wrong.length)errors.add('不要・重複変更');if(!g.retest)errors.add('回帰試験不足');
 }else throw Error('Unknown learning kind');
 if(a.hint)errors.add('ヒント依存');
 return {correct,independent:correct&&!a.hint,errors:[...errors]};
}
export function analyzeLearning(data,now=Date.now()){
 const rows=definitions.map(d=>{
 const all=(data[groups[d.kind]]||[]).filter(a=>d.kind==='compound'||d.kind==='topology'||a.topic===d.topic).slice().sort((a,b)=>Date.parse(a.date)-Date.parse(b.date));
 const recent=all.slice(-5),results=recent.map(a=>classify(d.kind,a)),n=results.length,good=results.filter(r=>r.independent).length;
 const errorCounts=new Map();for(const r of results)for(const e of r.errors)errorCounts.set(e,(errorCounts.get(e)||0)+1);
 const errors=[...errorCounts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
 const remaining=d.kind==='knowledge'?remainingKnowledge(all,d.topic).length:d.limit-new Set(all.map(a=>a.variant)).size;
 const due=d.kind==='knowledge'?nextReview(data.attempts||[],d.topic):null;
 const overdue=due!==null&&due<=now;
 // Smoothed recent failure ratio; unmeasured is distinct from failure.
 const risk=(n-good+1)/(n+2),priority=remaining<=0?-1:Math.round(risk*100)+(overdue?25:0)+(n===0?10:0);
 return {...d,n,total:all.length,good,rate:n?Math.round(good/n*100):null,remaining,due,overdue,errors,priority,reason:overdue?'復習期限到来':n===0?'未計測':good<n?'直近の自力正答不足':'定着・応用確認'};
 });
 return rows.sort((a,b)=>b.priority-a.priority||a.kind.localeCompare(b.kind)||a.topic-b.topic);
}
export function recommendLearning(data,now=Date.now()){
 return analyzeLearning(data,now).find(r=>r.remaining>0)||null;
}
