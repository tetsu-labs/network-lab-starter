import assert from 'node:assert/strict';
import {createPractice} from './dist/practice.js';
import {practiceLabs as labs,practiceOriginals} from './dist/practice-data.js';
import {manualEntries,manualFor,manualHtml,theoryIds,manualCommon} from './dist/practice-manual.js';
assert.equal(labs.length,13);assert.equal(practiceOriginals.length,34);
assert.deepEqual(Object.keys(manualEntries).map(Number),Array.from({length:34},(_,i)=>i));
assert.deepEqual(theoryIds,[17,21,24]);
assert.deepEqual([...new Set(labs.flatMap(l=>l.sources))].sort((a,b)=>a-b),Array.from({length:34},(_,i)=>i).filter(i=>!theoryIds.includes(i)));
for(const l of labs){assert.equal(manualFor(l.sources).length,l.sources.length);for(const id of l.sources)assert(manualEntries[id].length>30);}
assert.equal(manualFor([17,17,21,24]).length,3);assert.equal(manualFor([999]).length,0);
assert(manualEntries[5].includes('no channel-group'));assert(manualEntries[18].includes('10.0.12.6 200'));assert(manualEntries[32].includes('02:20'));
assert(manualCommon.includes('未実行'));assert(manualHtml([16]).includes('&lt;server-ip&gt;'));assert(!manualHtml([16]).includes('<server-ip>'));assert(manualHtml(theoryIds,{common:true}).includes('QoS'));
for(let i=0;i<34;i++)assert(labs.some(l=>l.sources.includes(i))||[17,21,24].includes(i));
const host={records:[{id:'original',passed:true}],practiceDrafts:{}},p=createPractice(host,()=>{},()=>{});
const a={id:'legacy-1',date:'2026-11-15T01:00:00Z',lab:1,checks:Array(6).fill(true),initial:'PT / PC1 SW1 PC2',config:'config',normal:'show output',symptom:'link failure',cause:'wrong vlan',recovery:'restore vlan',rollback:'restore original',evidence:'https://example.com/evidence',unresolved:'',weakness:'L2',seconds:120,hints:0,unknown:false,tests:labs[0].tests.map(()=>({result:'PASS',actual:'actual evidence'}))};
assert(p.complete(a));p.mergeBackup({drafts:{1:a},attempts:[a]});assert.equal(host.records.length,2);assert.equal(host.records[1].labId,'PT-01');assert.equal(host.records[1].practice.initial,a.initial);host.records[1].portfolio.readme='KEEP';p.mergeBackup({drafts:{1:{...a,initial:'DO NOT OVERWRITE'}},attempts:[a]});assert.equal(host.records.length,2);assert.equal(host.practiceDrafts[1].initial,a.initial);assert.equal(host.records[1].portfolio.readme,'KEEP');
const bad=structuredClone(a);bad.id='bad';bad.tests[0].result='未対応';assert(!p.complete(bad));const pending=structuredClone(a);pending.unresolved='未解決';assert(!p.complete(pending));const before=JSON.stringify(host);assert.throws(()=>p.mergeBackup({drafts:{wrong:a},attempts:[{...a,id:'another'}]}));assert.equal(JSON.stringify(host),before);
const restored=JSON.parse(JSON.stringify(host));const p2=createPractice(restored,()=>{},()=>{});assert.equal(p2.getState().attempts.length,1);assert.equal(p2.getState().drafts[1].initial,a.initial);
console.log('PASS: 34/13 mapping; migration deduplication; native records; portfolio/draft preservation; completion; atomic invalid import; full-backup round trip');

import {discoveryLab,discoveryHtml} from './dist/practice-supplement.js';
assert.equal(discoveryLab.id,'SUP-2.3');
assert.equal(discoveryLab.sections.length,8);
for(const command of ['no cdp enable','cdp enable','no lldp transmit','lldp transmit','show lldp neighbors','show cdp neighbors'])assert(discoveryHtml().includes(command));
assert(discoveryHtml().includes('採点対象外'));
assert.equal(labs.length,13);assert.equal(practiceOriginals.length,34);
console.log('PASS: discovery supplement reference; original plan unchanged');

import {ipv6StaticLab,ipv6StaticHtml} from './dist/practice-supplement.js';
assert.equal(ipv6StaticLab.id,'SUP-3.3');
assert.equal(ipv6StaticLab.sections.length,9);
for(const command of ['ipv6 unicast-routing','ipv6 route ::/0','2001:db8:20::10/128','2001:db8:13::2 200','2001:db8:13::1 200','no ipv6 route','no shutdown','show ipv6 route'])assert(ipv6StaticHtml().includes(command));
assert(ipv6StaticHtml().includes('採点対象外'));
assert.equal(labs.length,13);assert.equal(practiceOriginals.length,34);
console.log('PASS: IPv6 static route supplement; original plan unchanged');

import {natLab,natHtml} from './dist/practice-supplement.js';
assert.equal(natLab.id,'SUP-4.1');
assert.equal(natLab.sections.length,8);
for(const command of ['ip nat inside source static 192.168.10.10 198.51.100.10','ip nat pool LABPOOL 198.51.100.20 198.51.100.21','ip nat inside source list 10 pool LABPOOL','no ip nat outside','clear ip nat translation *','no ip nat inside source list 10 pool LABPOOL'])assert(natHtml().includes(command));
assert(natHtml().includes('採点対象外'));
assert.equal(labs.length,13);assert.equal(practiceOriginals.length,34);
console.log('PASS: NAT supplement reference; original plan unchanged');

import {voiceVlanLab,voiceVlanHtml,l3ChannelLab,l3ChannelHtml} from './dist/practice-supplement.js';
assert.equal(voiceVlanLab.id,'SUP-2.1');assert.equal(l3ChannelLab.id,'SUP-2.4');
for(const s of ['switchport access vlan 10','switchport voice vlan 20','no switchport voice vlan','show interfaces fa0/1 switchport'])assert(voiceVlanHtml().includes(s));
for(const s of ['no switchport','channel-group 1 mode active','interface port-channel 1','10.0.12.1','10.0.12.2','show etherchannel summary','no shutdown'])assert(l3ChannelHtml().includes(s));
for(const html of [voiceVlanHtml(),l3ChannelHtml()])assert(html.includes('採点対象外'));
assert.equal(labs.length,13);assert.equal(practiceOriginals.length,34);
console.log('PASS: voice VLAN and L3 EtherChannel supplemental references');

import {l2SecurityLab,l2SecurityHtml} from './dist/practice-supplement.js';
assert.equal(l2SecurityLab.id,'SUP-5.7');assert.equal(l2SecurityLab.sections.length,9);
for(const s of ['ip dhcp snooping vlan 10','ip dhcp snooping trust','no ip dhcp snooping trust','show ip dhcp snooping binding','ip arp inspection vlan 10','show ip arp inspection statistics','192.168.10.200','no ip arp inspection vlan 10'])assert(l2SecurityHtml().includes(s));
assert(l2SecurityHtml().includes('採点対象外'));assert.equal(labs.length,13);assert.equal(practiceOriginals.length,34);
console.log('PASS: DHCP snooping and DAI supplemental reference');

import {shuffledIncidentIds} from './dist/assessment-model.js';
const incidentFixture=Array.from({length:10},(_,i)=>({id:'INC-'+i}));
const originalIds=incidentFixture.map(x=>x.id);
assert.deepEqual(shuffledIncidentIds(incidentFixture,()=>0),[...originalIds.slice(1),originalIds[0]]);
assert.deepEqual(shuffledIncidentIds(incidentFixture,()=>0.999999),originalIds);
assert.deepEqual(incidentFixture.map(x=>x.id),originalIds);
assert.deepEqual(shuffledIncidentIds([],()=>{throw Error('unexpected RNG')}),[]);
assert.throws(()=>shuffledIncidentIds([{id:'A'},{id:'A'}]),/Duplicate/);
for(const bad of [-1,1,NaN,Infinity])assert.throws(()=>shuffledIncidentIds(incidentFixture,()=>bad),RangeError);
const permutations=new Set();
for(const a of [0.1,0.5,0.9])for(const b of [0.1,0.9]){
 const values=[a,b];permutations.add(shuffledIncidentIds(incidentFixture.slice(0,3),()=>values.shift()).join(','));
}
assert.equal(permutations.size,6);
console.log('PASS: unbiased incident order, all three-item permutations, no input mutation');

import {readFileSync as readVariantFixture} from 'node:fs';
import {vlanVariants,selectVlanVariant,variantFor,variantCauseMatches,vlanVariantObservation} from './dist/incident-variants.js';
const baseVlan=JSON.parse(readVariantFixture(new URL('./dist/scenarios.json',import.meta.url),'utf8')).find(x=>x.id==='INC-04');
assert.equal(variantFor(baseVlan,undefined),baseVlan);
assert.equal(variantFor(baseVlan,'invalid'),baseVlan);
assert.equal(selectVlanVariant(()=>0),vlanVariants[0].id);
assert.equal(selectVlanVariant(()=>0.999),vlanVariants[2].id);
assert.throws(()=>selectVlanVariant(()=>1),RangeError);
for(const v of vlanVariants){
 const l=variantFor(baseVlan,v.id);
 assert.equal(l.id,baseVlan.id);assert.equal(l.tests.length,baseVlan.tests.length);
 assert(l.symptom.includes('192.168.'+v.lan+'.1'));
 assert(l.fix.includes('FastEthernet0/'+v.port+'\nswitchport access vlan '+v.good));
 assert(l.inject.includes('vlan '+v.bad));assert.equal(l.rollback,l.fix);
 assert(variantCauseMatches(l,l.cause));assert(!variantCauseMatches(l,baseVlan.cause));
 assert(vlanVariantObservation(l,'show interfaces status',false).includes('connected '+v.bad));
 assert(vlanVariantObservation(l,'show interfaces status',true).includes('connected '+v.good));
 assert.equal(variantFor(baseVlan,JSON.parse(JSON.stringify({variantId:v.id})).variantId).fix,l.fix);
 assert(vlanVariantObservation(l,'show ip route',false).includes('未モデル化'));
}
assert.equal(baseVlan.fix,'interface FastEthernet0/1\nswitchport access vlan 10');
console.log('PASS: versioned VLAN variants and legacy compatibility');

import {trunkVariants,relayVariants,selectIncidentVariant,variantTopology,variantHelp} from './dist/incident-variants.js';
assert.equal(selectIncidentVariant('INC-05',1,()=>0),undefined);
assert.equal(selectIncidentVariant('INC-07',undefined,()=>0),undefined);
assert.equal(selectIncidentVariant('INC-04',1,()=>0),vlanVariants[0].id);
assert.equal(selectIncidentVariant('INC-05',2,()=>0.99),trunkVariants[2].id);
assert.equal(selectIncidentVariant('INC-07',2,()=>0),relayVariants[0].id);
assert.equal(selectIncidentVariant('INC-01',2,()=>0),undefined);
const variantFixtures=JSON.parse(readVariantFixture(new URL('./dist/scenarios.json',import.meta.url),'utf8'));
for(const [id,rows] of [['INC-05',trunkVariants],['INC-07',relayVariants]]){
 const base=variantFixtures.find(x=>x.id===id);
 for(const v of rows){
  const l=variantFor(base,v.id);
  assert.equal(l.id,id);assert.equal(l.tests.length,base.tests.length);
  assert.notEqual(l.fix,base.fix);assert(variantCauseMatches(l,l.cause));assert(!variantCauseMatches(l,base.cause));
  assert(variantTopology(l).length>20);assert(variantHelp(l).toLowerCase().includes(l.cmd.toLowerCase()));
  assert.equal(vlanVariantObservation(l,'show running-config',true).includes(id==='INC-05'?'allowed vlan '+v.good+','+v.other:v.server),true);
  assert.equal(variantFor(base,v.id).fix,l.fix);
  if(id==='INC-05'){assert(l.bad.endsWith(String(v.other)));assert(l.good.endsWith(v.good+','+v.other));}
  else {assert(l.good.includes('ip helper-address '+v.server));assert(l.bad.includes('not configured'));assert(vlanVariantObservation(l,'show ip route',false).includes(v.server.split('.').slice(0,3).join('.')));}
 }
}
console.log('PASS: versioned Trunk and DHCP Relay variants, policy compatibility, CLI/help consistency');

import {ospfVariants} from './dist/incident-variants.js';
assert.equal(selectIncidentVariant('INC-01',2,()=>0),undefined);
assert.equal(selectIncidentVariant('INC-01',3,()=>0),ospfVariants[0].id);
for(const v of ospfVariants){
 const l=variantFor(variantFixtures.find(x=>x.id==='INC-01'),v.id);
 assert(l.bad.includes('Hello '+v.hello));assert(l.good.includes('Hello 10'));
 assert(variantCauseMatches(l,l.cause));assert(!variantCauseMatches(l,'Hello 20と10が不一致'));
 assert.equal(vlanVariantObservation(l,'show ip ospf neighbor',false).split('\n').length,2);
 assert.equal(vlanVariantObservation(l,'show ip ospf neighbor',true).split('\n').length,3);
 assert(variantHelp(l).includes('show peer ospf timers'));
 assert(vlanVariantObservation(l,'show peer ospf timers',false).includes('Hello 10'));
 assert(variantTopology(l).includes(v.net));
}
console.log('PASS: OSPF versioned timer variants and observation consistency');
