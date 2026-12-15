import {buildTopics,buildQuestion,gradeBuild,buildSolution} from './learning-build-model.js';
import {buildHints,revealHint,shownHints} from './learning-retention-model.js';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function mountBuild(root,data,save,toast,state){
 const history=data.buildAttempts??(data.buildAttempts=[]);
 const render=()=>{
 const done=history.filter(a=>!a.hint&&gradeBuild(buildQuestion(a.topic,a.variant),a.config).passed).length;
 root.innerHTML='<h2>複数行Config・自力構築試験</h2><p>模擬採点：新規機器のグローバル設定モードから入力する。対応コマンドのみ。実際のIOS・Packet Tracerの動作保証ではない。</p><p>自力正答 '+done+' / '+history.length+' 件（知識チェック・実技合格と別集計）</p>'+buildTopics.map((t,i)=>'<button class="btn" data-build="'+i+'" '+(state.active?'disabled':'')+'>'+esc(t)+'</button>').join(' ')+'<div id="build-work"></div>';
 const work=root.querySelector('#build-work');
 if(state.active){
 const a=state.active,q=buildQuestion(a.topic,a.variant),hints=buildHints(q);
 work.innerHTML='<p>'+esc(q.prompt)+'</p><form><label>Config<textarea name="config" rows="15" maxlength="12000" required spellcheck="false" autocapitalize="off" autocorrect="off" autocomplete="off">'+esc(a.config)+'</textarea></label><button type="button" class="btn" id="build-hint">次のヒント（最大3段階・自力対象外）</button><p style="white-space:pre-wrap" id="build-hint-text">'+esc(shownHints(a,hints))+'</p><button class="btn primary">採点・確定</button></form>';
 const form=work.querySelector('form');form.oninput=()=>{a.config=form.elements.config.value;};const hb=work.querySelector('#build-hint');hb.disabled=(a.hintLevel||0)>=hints.length;hb.onclick=()=>{work.querySelector('#build-hint-text').textContent=revealHint(a,hints);hb.disabled=a.hintLevel>=hints.length;};
 form.onsubmit=e=>{e.preventDefault();const record={id:crypto.randomUUID(),topic:a.topic,variant:a.variant,config:form.elements.config.value,hint:a.hint,date:new Date().toISOString()};history.push(record);if(!save()){history.pop();return;}state.feedback=record;state.active=null;render();};
 }else if(state.feedback){const a=state.feedback,q=buildQuestion(a.topic,a.variant),r=gradeBuild(q,a.config);work.innerHTML='<h3>'+ (r.passed&&!a.hint?'自力正答':r.passed?'ヒント付き正答':'要修正')+'</h3>'+r.checks.map(c=>'<p>'+(c.ok?'○':'×')+' '+esc(c.label)+'</p>').join('')+r.errors.map(e=>'<p>'+esc(e)+'</p>').join('')+'<details><summary>参考Config</summary><pre>'+esc(buildSolution(q))+'</pre></details>';}
 else work.textContent='分野を選択して開始。';
 root.querySelectorAll('[data-build]').forEach(b=>b.onclick=()=>{if(state.active)return;const topic=Number(b.dataset.build),used=new Set(history.filter(a=>a.topic===topic).map(a=>a.variant)),pool=Array.from({length:200},(_,i)=>i).filter(i=>!used.has(i));if(!pool.length){toast('未使用変種なし');return;}state.active={topic,variant:pool[Math.floor(Math.random()*pool.length)],hint:false,config:''};state.feedback=null;render();});
 };render();
}
