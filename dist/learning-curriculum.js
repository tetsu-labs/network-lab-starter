import {curriculum} from './learning-curriculum-model.js';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function renderCurriculum(root,host){
 const r=curriculum(host);
 root.innerHTML='<h2>実践学習カリキュラム</h2><p>到達条件を満たす順に進む推奨ルート。進行は既存履歴から自動集計し、別の学習記録を作らない。</p><p>条件達成 '+r.completed+'/6段階。'+(r.next?'次の優先段階：'+esc(r.stages.find(s=>s.id===r.next).title):'設定した全目標を達成（実務能力・CCNA合格の保証ではない）')+'</p>'+r.stages.map(s=>'<details '+(s.id===r.next?'open':'')+'><summary>'+esc(s.title)+' — '+(s.met?'条件達成':'未達')+'</summary><p>'+esc(s.goal)+'</p><ul>'+s.checks.map(c=>'<li>'+esc(c.label)+'：'+c.done+'/'+c.total+' '+esc(c.unit)+' '+(c.met?'○':'未達')+'</li>').join('')+'</ul></details>').join('')+'<p>実技記録は自己申告。実際のPacket Tracer操作は13 Lab画面で行う。試験対策は公式出題範囲と別途模試で補完する。目標値は個人学習用の暫定基準で、業界認定基準ではない。</p><button class="btn" id="curriculum-practice">13 Lab実技へ</button><button class="btn" id="curriculum-next">弱点・問題選択へ</button>';
 root.querySelector('#curriculum-practice').onclick=()=>document.querySelector('nav [data-page="practice"]')?.click();
 root.querySelector('#curriculum-next').onclick=()=>document.querySelector('#learning-adaptive')?.scrollIntoView({block:'start'});
}
