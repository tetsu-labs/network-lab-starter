import {topics,question,result} from './learning-model.js';
import {buildTopics,buildQuestion,gradeBuild} from './learning-build-model.js';
import {scenario,gradeCompound} from './learning-compound-model.js';
import {topologyQuestion,gradeTopology} from './learning-topology-model.js';
import {retention} from './learning-retention-model.js';
import {practiceLabs} from './practice-data.js';
export const plan=[
 {id:'baseline',title:'1. 学習前の測定',goal:'教材を見ずに現状を測る。誤答でも事前測定は完了。'},
 {id:'foundation',title:'2. L2・IP基礎',goal:'サブネット、VLAN、STP、静的経路。実技Lab 1–5。'},
 {id:'services',title:'3. L3・サービス構築',goal:'OSPF、ACL、NAT、DHCP。実技Lab 6–8。'},
 {id:'integrate',title:'4. 拠点統合・障害対応',goal:'複数機器構築、複合障害、管理・無線・冗長化・変更管理。実技Lab 9–13。'},
 {id:'transfer',title:'5. 未見障害・学習後測定',goal:'第三者の未見障害と事後測定。'},
 {id:'retain',title:'6. 長期定着',goal:'実際に30日以上空けた再試験。'}
];
const sorted=(xs,now)=>xs.filter(a=>Number.isFinite(Date.parse(a.date))&&Date.parse(a.date)<=now).slice().sort((a,b)=>Date.parse(a.date)-Date.parse(b.date));
function latestDistinct(xs,key,n){const seen=new Set(),out=[];for(const a of xs.slice().reverse()){const k=key(a);if(seen.has(k))continue;seen.add(k);out.push(a);if(out.length===n)break;}return out;}
const check=(label,done,total,unit='件')=>({label,done,total,unit,met:done>=total});
const nonempty=x=>typeof x==='string'&&!!x.trim();
function completePractice(a){const l=practiceLabs[a?.lab-1];return !!l&&Array.isArray(a.checks)&&a.checks.length===6&&a.checks.every(x=>x===true)&&Array.isArray(a.tests)&&a.tests.length===l.tests.length&&a.tests.every(t=>t?.result==='PASS'&&nonempty(t.actual))&&['initial','config','normal','symptom','cause','recovery','rollback','evidence'].every(k=>nonempty(a[k]))&&typeof a.unresolved==='string'&&!a.unresolved.trim();}
export function curriculum(host,now=Date.now()){
 const d=host.learningPilot||{},ks=sorted(d.attempts||[],now),bs=sorted(d.buildAttempts||[],now),cs=sorted(d.compoundAttempts||[],now),ts=sorted(d.topologyAttempts||[],now),ps=sorted((host.records||[]).filter(r=>r.practice&&!r.aws).map(r=>r.practice),now);
 const knowledge=(ids)=>ids.filter(t=>{const xs=latestDistinct(ks.filter(a=>a.topic===t&&['practice','review','post'].includes(a.mode)),a=>question(t,a.variant).prompt,3);return xs.length===3&&xs.every(result);}).length;
 const build=(ids)=>ids.filter(t=>{const xs=latestDistinct(bs.filter(a=>a.topic===t),a=>JSON.stringify(buildQuestion(t,a.variant).sections)+'|'+JSON.stringify(buildQuestion(t,a.variant).global),3);return xs.length===3&&xs.every(a=>!a.hint&&gradeBuild(buildQuestion(t,a.variant),a.config).passed);}).length;
 const labs=(ids)=>ids.filter(id=>completePractice(ps.filter(a=>a.lab===id).at(-1))).length;
 const recentCompound=latestDistinct(cs.filter(a=>a.auditVersion===2),a=>a.variant,5);
 const recentTopo=latestDistinct(ts,a=>topologyQuestion(a.variant).family,3);
 const baseline=topics.filter((_,t)=>ks.some(a=>a.topic===t&&a.mode==='baseline')).length;
 const post=topics.filter((_,t)=>{const b=ks.find(a=>a.topic===t&&a.mode==='baseline');if(!b)return false;const p=ks.filter(a=>a.topic===t&&a.mode==='post'&&Date.parse(a.date)>Date.parse(b.date)&&question(t,a.variant).prompt!==question(t,b.variant).prompt&&ks.some(x=>x.topic===t&&x.mode==='practice'&&Date.parse(x.date)>Date.parse(b.date)&&Date.parse(x.date)<Date.parse(a.date))).at(-1);return !!p&&result(p);}).length;
 const unseen=ps.filter(a=>a.unknown===true).slice(-10),solved=unseen.filter(a=>a.hints===0&&completePractice(a)).length;
 const delayed=retention(ks,now).totals.find(x=>x.days===30);
 const checks=[
 [check('事前測定済み分野',baseline,5,'分野')],
 [check('直近3つの異なる設問を自力正答',knowledge([0,1,2,3]),4,'分野'),check('直近3つの異なるConfigを自力合格',build([0,1]),2,'分野'),check('実技Lab 1–5の最新記録充足（自己申告）',labs([1,2,3,4,5]),5,'Lab')],
 [check('DHCP Relay知識の直近3設問自力正答',knowledge([4]),1,'分野'),check('OSPF・ACL・NAT・DHCPの直近3 Config自力合格',build([2,3,4,5]),4,'分野'),check('実技Lab 6–8の最新記録充足（自己申告）',labs([6,7,8]),3,'Lab')],
 [check('3構成別の最新統合構築自力合格',recentTopo.filter(a=>!a.hint&&gradeTopology(topologyQuestion(a.variant),a.configs).passed).length,3,'構成'),check('直近5複合障害の順序付き自力解決',recentCompound.filter(a=>gradeCompound(scenario(a.variant),a).independent).length,5),check('実技Lab 9–13の最新記録充足（自己申告）',labs([9,10,11,12,13]),5,'Lab')],
 [check('事前・練習・事後の順を満たす自力事後正答',post,5,'分野'),check('第三者未見障害の自己申告記録',unseen.length,10),check('直近10未見障害のヒントなし記録充足',solved,8)],
 [check('30日以上の測定分野',delayed.n,5,'分野'),check('30日以上の自力正答',delayed.good,4,'分野')]
 ];
 const stages=plan.map((p,i)=>({...p,checks:checks[i],met:checks[i].every(c=>c.met)}));
 return {stages,next:stages.find(s=>!s.met)?.id||null,completed:stages.filter(s=>s.met).length};
}
