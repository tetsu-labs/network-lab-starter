// No AWS API, no secrets, no remote state access. Local-only apply/destroy.
import {labs} from '../dist/terraform-data.js';
import {mkdtempSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname} from 'node:path';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const root=mkdtempSync(join(tmpdir(),'netlab-tf-'));
const env={...process.env,TF_IN_AUTOMATION:'1',TF_INPUT:'0'};
function run(cwd,args,expected=0){const r=spawnSync('terraform',args,{cwd,env,encoding:'utf8'});assert.equal(r.status,expected,r.stderr||r.error?.message||r.stdout);return r.stdout}
try{
 for(const l of labs.filter(l=>l.kind!=='simulation')){
 const cwd=join(root,String(l.id));mkdirSync(cwd);
 for(const [name,code] of Object.entries(l.files)){const path=join(cwd,name);mkdirSync(dirname(path),{recursive:true});writeFileSync(path,code)}
 run(cwd,['fmt','-recursive']);run(cwd,['init','-backend=false','-input=false']);run(cwd,['validate']);
 if(l.kind==='local'){
 run(cwd,['plan','-out=lab.plan']);run(cwd,['apply','lab.plan']);
 if(l.id===1||l.id===5)assert.equal(run(cwd,['output','-raw','label']).trim(),l.id===1?'NETLAB':'NETWORK');
 run(cwd,['plan','-detailed-exitcode']);run(cwd,['destroy','-auto-approve']);assert.equal(run(cwd,['state','list']).trim(),'');
 }
 console.log('PASS',l.id,l.kind==='local'?'local lifecycle':'syntax/provider schema only');
 }
}finally{rmSync(root,{recursive:true,force:true})}
