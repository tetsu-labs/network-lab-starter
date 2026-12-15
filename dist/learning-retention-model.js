import {topics,result,question} from './learning-model.js';
const DAY=86400000;
export const intervals=Object.freeze([1,7,30]);
// Measure the first unseen, unaided-or-assisted review after a gap from the preceding attempt.
// No extrapolation, no same-day practice counted. One sample per topic per interval: latest eligible pair.
export function retention(attempts,now=Date.now()){
 const rows=topics.map((name,topic)=>{
 const ordered=attempts.filter(a=>a.topic===topic&&Date.parse(a.date)<=now).slice().sort((a,b)=>Date.parse(a.date)-Date.parse(b.date));
 const used=new Set(),samples={};
 for(let i=0;i<ordered.length;i++){
 const a=ordered[i],key=question(topic,a.variant).prompt,fresh=!used.has(key);used.add(key);
 if(i===0||!fresh||a.mode!=='review')continue;
 const prev=ordered[i-1],gap=(Date.parse(a.date)-Date.parse(prev.date))/DAY;
 if(!result(prev))continue;
 const threshold=[...intervals].reverse().find(d=>gap>=d);
 if(threshold!==undefined)samples[threshold]={passed:result(a),gap,from:prev.date,to:a.date};
 }
 return {topic,name,samples};
 });
 return {rows,totals:intervals.map(days=>{const eligible=rows.map(r=>r.samples[days]).filter(Boolean),n=eligible.length,good=eligible.filter(s=>s.passed).length;return {days,n,good,rate:n?Math.round(good/n*100):null};})};
}
export function knowledgeHints(q,topic){
 const first=['IPをネットワーク部とホスト部に分ける。','同じVLANが両端で転送可能か確認。','宛先と対向ルータのアドレスを分けて考える。','Root選出は識別子の大小比較。','ブロードキャストがルータを越えない点を考える。'][topic];
 return [first,q.hint,'解答例: '+q.answers.join(' / ')];
}
export function buildHints(q){
 return ['要件を機器・設定モード・必要な値に分解する。',q.hint,'必要な設定コンテキスト: '+Object.keys(q.sections).join(' / ')+(q.global.length?' / global':'')];
}
export function revealHint(state,hints){const old=Number.isInteger(state.hintLevel)?state.hintLevel:state.hint?1:0;state.hintLevel=Math.min(hints.length,old+1);state.hint=true;return hints.slice(0,state.hintLevel).join('\n');}
export function shownHints(state,hints){return hints.slice(0,state.hintLevel??(state.hint?1:0)).join('\n');}
