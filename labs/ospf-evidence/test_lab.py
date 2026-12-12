import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('lab',Path(__file__).with_name('lab.py'))
lab=importlib.util.module_from_spec(s);s.loader.exec_module(lab)

def synthetic_output(spec):
    # All outputs in this function are synthetic fixtures, never PT execution.
    name=spec['id'];stage=spec['stage']
    text='SYNTHETIC UNIT TEST ONLY\n'+spec['command']+'\n'
    if 'neighbors-' in name:
        ids=[v for k,v in lab.RID.items() if k!=spec['device']]
        if stage=='fault':ids=['1.1.1.1']
        if stage=='failover':ids=['3.3.3.3']
        return text+'Neighbor ID Pri State Dead Time Address Interface\n'+'\n'.join(f'{id} 1 FULL/DR 00:00:31 10.0.0.1 Gi0/1' for id in ids)
    if 'ping-HQ-A' in name:
        return text+'Pinging 192.168.20.10\nPackets: Sent = 4, Received = 4, Lost = 0 (0% loss)\n'
    if 'timers-' in name:
        address='10.0.0.5' if spec['device']=='R2' else '10.0.0.6'
        hello=20 if spec['device']=='R2' else 10
        return text+f'GigabitEthernet0/2 is up, line protocol is up\nInternet Address {address}/30, Area 0\nTimer intervals configured, Hello {hello}, Dead 40, Wait 40\n'
    if 'route-R1' in name:
        return text+'O 192.168.20.0/24 [110/3] via 10.0.0.10, 00:01:01, GigabitEthernet0/2\n'
    if 'trace-HQ-A' in name:
        return text+'Tracing route to 192.168.20.10\n1 1 ms 192.168.10.1\n2 1 ms 10.0.0.10\n3 1 ms 10.0.0.5\n4 1 ms 192.168.20.10\n'
    if 'acl-B-HQ' in name:
        acl='Extended IP access list BRANCHB-IN\n 10 deny ip 192.168.30.0 0.0.0.255 192.168.10.0 0.0.0.255 ({count} matches)\n 20 permit ip any any\n'
        return text+'=== ACL BEFORE ===\n'+acl.format(count=2)+'PC-B> ping 192.168.10.10\nPackets: Sent = 4, Received = 0, Lost = 4 (100% loss)\n=== ACL AFTER ===\n'+acl.format(count=6)
    raise AssertionError(spec)

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'session';self.data=lab.init(self.root)
    def write(self):
        (self.root/'session.json').write_text(json.dumps(self.data),encoding='utf-8')
    def fill_synthetic(self):
        self.data.update(operator='SYNTHETIC UNIT TEST ONLY',software_version='synthetic',started_at='2026-11-25T10:00:00+09:00',finished_at='2026-11-25T10:05:00+09:00',cause='fixture',recovery_steps='fixture',rollback_condition='fixture',outage_observation='fixture')
        for spec,row in zip(lab.SPECS,self.data['checks']):
            row.update(status='PASS',note='Synthetic assertion, NOT real device evidence')
            text=synthetic_output(spec)
            lab.inside(self.root,spec['file']).write_text(text,encoding='utf-8')
        (self.root/'topology.pkt').write_bytes(b'SYNTHETIC NOT A REAL PACKET TRACER FILE')
        self.write()
    def test_new_workspace_is_not_complete(self):
        r=lab.review(self.root);self.assertEqual(r['classification'],'INCOMPLETE');self.assertEqual(r['passed'],0)
    def test_pass_without_logs_is_not_complete(self):
        for r in self.data['checks']:r.update(status='PASS',note='claim')
        self.write();self.assertTrue(lab.review(self.root)['issues'])
    def test_full_fixture_is_explicitly_self_reported(self):
        self.fill_synthetic();r=lab.review(self.root)
        self.assertEqual(r['issues'],[]);self.assertEqual(r['classification'],'SELF_REPORTED_COMPLETE')
        self.assertFalse(r['independent_verification']);self.assertFalse(r['packet_tracer_executed_by_tool'])
        self.assertEqual(r['seconds'],300)
    def test_failed_check_remains_incomplete(self):
        self.fill_synthetic();self.data['checks'][0]['status']='FAIL';self.write()
        self.assertEqual(lab.review(self.root)['classification'],'INCOMPLETE')
    def test_missing_or_wrong_neighbor_rejected(self):
        self.fill_synthetic();(self.root/'evidence/final/neighbors-R1.txt').write_text('9.9.9.9 1 FULL/DR 00:00:31 10.0.0.1 Gi0/1\n',encoding='utf-8')
        self.assertTrue(any('FULL' in i for i in lab.review(self.root)['issues']))
    def test_duplicate_ids_rejected(self):
        self.data['checks'][1]['id']=self.data['checks'][0]['id'];self.write()
        with self.assertRaises(ValueError):lab.review(self.root)
    def test_escape_and_symlink_rejected(self):
        self.fill_synthetic();self.data['pkt_file']='../escape.pkt';self.write()
        with self.assertRaises(ValueError):lab.review(self.root)
        p=self.root/'evidence/final/neighbors-R1.txt';p.unlink()
        try:p.symlink_to(Path(self.tmp.name)/'outside')
        except OSError:self.skipTest('symlink creation is not available on this host')
        with self.assertRaises(ValueError):lab.inside(self.root,'evidence/final/neighbors-R1.txt')
    def test_hash_changes_after_edit(self):
        self.fill_synthetic();a=lab.review(self.root)['files'][0]['sha256']
        p=lab.inside(self.root,lab.SPECS[0]['file']);p.write_text(p.read_text()+'\nchanged\n')
        self.assertNotEqual(a,lab.review(self.root)['files'][0]['sha256'])
    def test_no_overwrite_existing_workspace(self):
        p=self.root/'session.json';before=p.read_bytes()
        with self.assertRaises(ValueError):lab.init(self.root)
        self.assertEqual(before,p.read_bytes())
    def test_report_and_invalid_timestamp(self):
        self.fill_synthetic();self.data['finished_at']='2026-11-25T09:00:00+09:00';self.write()
        out=Path(self.tmp.name)/'report';r=lab.report(self.root,out)
        self.assertTrue(r['issues']);self.assertTrue((out/'REPORT.md').is_file())
        with self.assertRaises(ValueError):lab.report(self.root,self.root/'report')
    def test_full_parser_ignores_prompts_and_two_way(self):
        text='R1# show ip ospf neighbor\n2.2.2.2 1 FULL/BDR 00:00:39 10.0.0.2 Gi0/1\n3.3.3.3 1 2WAY/DROTHER 00:00:39 10.0.0.10 Gi0/2\n'
        self.assertEqual(lab.neighbors(text),['2.2.2.2'])
    def test_empty_pkt_and_boolean_hints_rejected(self):
        self.fill_synthetic();(self.root/'topology.pkt').write_bytes(b'');self.data['hints_used']=True;self.write()
        issues=lab.review(self.root)['issues'];self.assertTrue(any('.pkt' in i for i in issues));self.assertTrue(any('hints' in i for i in issues))

if __name__=='__main__':unittest.main()

