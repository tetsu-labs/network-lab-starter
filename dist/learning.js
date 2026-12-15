import {topics,question,grade,emptyLearning,nextVariant,nextReview,comparison,result} from './learning-model.js';
import {mountBuild} from './learning-build.js';
import {mountCompound} from './learning-compound.js';
import {mountTopology} from './learning-topology.js';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function createLearning(state,save,toast){
 let active=null,feedback=null,buildState={active:null,feedback:null},compoundState={active:null,feedback:null},topologyState={active:null,feedback:null};
 const data=()=>state.learningPilot??(state.learningPilot=emptyLearning());
 function shell(){return '<div id="learning-root"></div>'}
 function mount(root){
 const render=()=>{const attempts=data().attempts,c=comparison(attempts),now=Date.now();
 root.innerHTML='<div class="eyebrow">TRANSFER PRACTICE / PILOT</div><h1>自力構築・定着チェック</h1><p>5分野の数値・設定を変えて回答する。既存実技評価とは別の構造化回答テスト。Packet Tracerの操作・実務能力は測定しない。</p><section class="panel"><h2>学習前後の比較</h2><p>対応する分野のみ集計：'+c.n+'/5　前 '+(c.before??'—')+'% → 後 '+(c.after??'—')+'%</p><p>初回の事前・事後を固定。事前は学習開始前に、事後は実機練習後に実施する。過去問題と異なる変種を使うが、同じ技能・難度が完全に等価とは限らない。</p><table><thead><tr><th>分野</th><th>事前</th><th>事後</th><th>次の復習</th><th>開始</th></tr></thead><tbody>'+c.rows.map(row=>{const due=nextReview(attempts,row.topic),trained=attempts.some(x=>x.topic===row.topic&&x.mode==='practice');return '<tr><td>'+esc(topics[row.topic])+'</td><td>'+(row.before===null?'—':row.before?'○':'×')+'</td><td>'+(row.after===null?'—':row.after?'○':'×')+'</td><td>'+(due===null?'未設定':due<=now?'期限到来':new Date(due).toLocaleDateString('ja-JP'))+'</td><td>'+[['baseline','事前',row.before!==null||attempts.some(x=>x.topic===row.topic)],['practice','練習',false],['post','事後',row.before===null||row.after!==null||!trained],['review','復習',due===null||due>now]].map(([m,label,disabled])=>'<button class="btn" data-mode="'+m+'" data-topic="'+row.topic+'" '+(disabled||active?'disabled':'')+'>'+label+'</button>').join(' ')+'</td></tr>'}).join('')+'</tbody></table></section><section class="panel" id="learning-question"></section><section class="panel" id="learning-build"></section><section class="panel" id="learning-compound"></section><section class="panel" id="learning-topology"></section><p class="muted">正答条件は2欄とも正解・ヒントなし。復習は1日→7日→30日、誤答で1日に戻る。ブラウザ内保存・既存JSONバックアップに含む。</p>';
 mountBuild(root.querySelector('#learning-build'),data(),save,toast,buildState);
 mountCompound(root.querySelector('#learning-compound'),data(),save,toast,compoundState);
 mountTopology(root.querySelector('#learning-topology'),data(),save,toast,topologyState);
 const qroot=root.querySelector('#learning-question');
 if(active){const q=question(active.topic,active.variant);qroot.innerHTML='<h2>'+esc(topics[active.topic])+' / '+esc(active.mode)+'</h2><p>'+esc(q.prompt)+'</p><form id="learning-form">'+q.fields.map((f,i)=>'<label>'+esc(f)+'<input name="a'+i+'" maxlength="500" required autocomplete="off" value="'+esc(active.answers[i])+'"></label>').join('')+(active.mode==='practice'||active.mode==='review'?'<button type="button" class="btn" id="learning-hint">ヒント</button><p id="learning-hint-text">'+(active.hint?esc(q.hint):'')+'</p>':'')+'<button class="btn primary">回答を確定</button></form><p>中断する場合は他の画面へ移動しても、このタブ内では回答を保持します。再読み込みで未提出回答は失われます。</p>';
 const form=qroot.querySelector('form');form.oninput=()=>{active.answers=[form.elements.a0.value,form.elements.a1.value]};const hint=qroot.querySelector('#learning-hint');if(hint)hint.onclick=()=>{active.hint=true;qroot.querySelector('#learning-hint-text').textContent=q.hint};
 form.onsubmit=e=>{e.preventDefault();const a={id:crypto.randomUUID(),topic:active.topic,variant:active.variant,mode:active.mode,answers:[form.elements.a0.value,form.elements.a1.value],hint:active.hint,date:new Date().toISOString(),seconds:Math.max(0,Math.floor((Date.now()-active.start)/1000))};data().attempts.push(a);if(!save()){data().attempts.pop();return;}feedback={a,q};active=null;render()};}
 else if(feedback){const {a,q}=feedback;const marks=grade(q,a.answers);qroot.innerHTML='<h2>'+ (result(a)?'自力正答':'要復習')+'</h2><p>'+esc(q.prompt)+'</p>'+q.fields.map((f,i)=>'<p>'+esc(f)+'：'+(marks[i]?'○':'×')+'　回答 '+esc(a.answers[i])+' ／ 正解 '+esc(q.answers[i])+'</p>').join('')+'<p>'+esc(q.reason)+'</p>';}
 else qroot.textContent='事前テストから開始してください。';
 root.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{if(active)return;const topic=Number(b.dataset.topic),variant=nextVariant(data().attempts,topic);if(variant===null){toast('未使用の変種がありません');return;}active={topic,variant,mode:b.dataset.mode,answers:['',''],hint:false,start:Date.now()};feedback=null;render()});
 };render();
 }
 return {shell,mount};
}
