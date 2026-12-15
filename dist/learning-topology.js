import {topologyQuestion,gradeTopology,topologySolutions,nextTopology} from './learning-topology-model.js';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function mountTopology(root,data,save,toast,state){
 const history=data.topologyAttempts??(data.topologyAttempts=[]);
 function render(){
 const done=history.filter(a=>!a.hint&&gradeTopology(topologyQuestion(a.variant),a.configs).passed).length;
 root.innerHTML='<h2>複数機器・統合構築試験</h2><p>2拠点・3拠点直列・三角冗長の3構成×40設定値。模擬の要件照合であり、実際のOSPF隣接・疎通は測定しない。</p><p>自力合格 '+done+' / '+history.length+' 件</p><button class="btn primary" id="topology-start" '+(state.active?'disabled':'')+'>未使用構成を生成</button><div id="topology-work"></div>';
 const work=root.querySelector('#topology-work');
 root.querySelector('#topology-start').onclick=()=>{const variant=nextTopology(history);if(variant===null){toast('未使用構成なし');return;}const q=topologyQuestion(variant);state.active={variant,hint:false,start:Date.now(),configs:Object.fromEntries(q.names.map(n=>[n,'']))};state.feedback=null;render();};
 if(state.active){
 const a=state.active,q=topologyQuestion(a.variant);
 work.innerHTML='<h3>'+esc(q.family)+'</h3><p>'+esc(q.requirements)+'</p><h4>LAN設計（/24）</h4><ul>'+q.lans.map(l=>'<li>'+esc(l.name+' '+l.port+' GW '+l.gateway+' / PC '+l.host)+'</li>').join('')+'</ul><h4>機器間配線・IP（/30）</h4><ul>'+q.links.map(l=>'<li>'+esc(l.a+' '+l.ap+' '+l.aip+' ↔ '+l.b+' '+l.bp+' '+l.bip)+'</li>').join('')+'</ul><form>'+q.names.map(n=>'<label>'+n+' Config<textarea name="'+n+'" rows="12" maxlength="12000" required spellcheck="false" autocapitalize="off" autocorrect="off" autocomplete="off">'+esc(a.configs[n])+'</textarea></label>').join('')+'<button class="btn" type="button" id="topology-hint">ヒント（自力対象外）</button><p id="topology-hint-text">'+(a.hint?'各機器のLAN・Transitを設定し、OSPFで全直結ネットワークを広告する。LANのみpassive。':'')+'</p><button class="btn primary">全機器を採点</button></form>';
 const form=work.querySelector('form');form.oninput=()=>{for(const n of q.names)a.configs[n]=form.elements[n].value;};
 work.querySelector('#topology-hint').onclick=()=>{a.hint=true;work.querySelector('#topology-hint-text').textContent='各機器のLAN・Transitを設定し、OSPFで全直結ネットワークを広告する。LANのみpassive。';};
 form.onsubmit=e=>{e.preventDefault();const record={id:crypto.randomUUID(),variant:a.variant,hint:a.hint,configs:Object.fromEntries(q.names.map(n=>[n,form.elements[n].value])),date:new Date().toISOString(),seconds:Math.max(0,Math.floor((Date.now()-a.start)/1000))};history.push(record);if(!save()){history.pop();return;}state.active=null;state.feedback=record;render();};
 }else if(state.feedback){const a=state.feedback,q=topologyQuestion(a.variant),r=gradeTopology(q,a.configs),sol=topologySolutions(q);work.innerHTML='<h3>'+(r.passed&&!a.hint?'自力合格':r.passed?'ヒント付き合格':'要修正')+'</h3>'+q.names.map(n=>'<h4>'+n+'</h4>'+r.results[n].checks.map(c=>'<p>'+(c.ok?'○':'×')+' '+esc(c.label)+'</p>').join('')+r.results[n].errors.map(e=>'<p>'+esc(e)+'</p>').join('')).join('')+'<h4>構成要件の推定整合性（実測ではない）</h4>'+r.adjacency.map(l=>'<p>'+l.a+' ↔ '+l.b+' '+(l.full?'整合':'未達')+'</p>').join('')+r.pairs.map(p=>'<p>LAN '+p.a+' ↔ '+p.b+' '+(p.reachable?'到達可能と推定':'未達')+'</p>').join('')+'<details><summary>参考Config</summary>'+q.names.map(n=>'<h4>'+n+'</h4><pre>'+esc(sol[n])+'</pre>').join('')+'</details>';}
 else work.textContent='未使用構成を生成して開始してください。';
 }render();
}
