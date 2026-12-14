import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
import test_lab
from observations import validate_output

lab = test_lab.lab


class EngineeringTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_lab.EvidenceTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root

    def spec(self, id):
        return next(s for s in lab.SPECS if s['id'] == id)

    def test_all_27_saved_output_types(self):
        for spec in lab.SPECS:
            with self.subTest(check=spec['id']):
                self.assertEqual(validate_output(spec, test_lab.synthetic_output(spec))['status'], 'PASS')

    def test_failed_ping_cannot_be_pass(self):
        spec = self.spec('final.ping-HQ-A')
        text = test_lab.synthetic_output(spec).replace('Received = 4, Lost = 0', 'Received = 3, Lost = 1')
        self.assertEqual(validate_output(spec, text)['status'], 'FAIL')

    def test_mixed_ping_attempts_and_wrong_destination(self):
        spec = self.spec('final.ping-HQ-A')
        text = test_lab.synthetic_output(spec)
        self.assertEqual(validate_output(spec, text + text)['status'], 'REVIEW_REQUIRED')
        self.assertEqual(validate_output(spec, text.replace('192.168.20.10', '192.168.20.100'))['status'], 'REVIEW_REQUIRED')

    def test_nonzero_old_acl_counter_is_insufficient(self):
        spec = self.spec('final.acl-B-HQ')
        text = test_lab.synthetic_output(spec).replace('(6 matches)', '(2 matches)')
        self.assertEqual(validate_output(spec, text)['status'], 'FAIL')
        self.assertEqual(validate_output(spec, text.replace('=== ACL BEFORE ===', 'BEFORE'))['status'], 'REVIEW_REQUIRED')

    def test_acl_cannot_use_unrelated_policy_or_allowed_ping(self):
        spec = self.spec('final.acl-B-HQ')
        text = test_lab.synthetic_output(spec)
        self.assertEqual(validate_output(spec, text.replace('BRANCHB-IN', 'UNRELATED'))['status'], 'REVIEW_REQUIRED')
        self.assertEqual(validate_output(spec, text.replace('Received = 0', 'Received = 4'))['status'], 'FAIL')

    def test_acl_scopes_to_named_stanza_after_other_acls(self):
        spec = self.spec('final.acl-B-HQ')
        text = test_lab.synthetic_output(spec)
        unrelated = 'Extended IP access list UNRELATED\n 10 permit ip any any\n'
        text = text.replace('Extended IP access list BRANCHB-IN', unrelated + 'Extended IP access list BRANCHB-IN')
        self.assertEqual(validate_output(spec, text)['status'], 'PASS')

    def test_static_or_wrong_next_hop_rejected(self):
        spec = self.spec('failover.route-R1')
        text = test_lab.synthetic_output(spec)
        self.assertEqual(validate_output(spec, text.replace('via 10.0.0.10', 'via 10.0.0.2'))['status'], 'FAIL')
        self.assertEqual(validate_output(spec, text.replace('O 192.', 'S 192.'))['status'], 'FAIL')

    def test_traceroute_must_reach_destination_in_hop_rows(self):
        spec = self.spec('failover.trace-HQ-A')
        text = test_lab.synthetic_output(spec).replace('4 1 ms 192.168.20.10', '4 * * *')
        self.assertEqual(validate_output(spec, text)['status'], 'FAIL')

    def test_hello_values_are_checked_not_just_length(self):
        spec = self.spec('fault.timers-R2')
        text = test_lab.synthetic_output(spec)
        self.assertEqual(validate_output(spec, text.replace('Hello 20', 'Hello 10'))['status'], 'FAIL')
        self.assertEqual(validate_output(spec, text.replace('10.0.0.5/30', '10.0.0.6/30'))['status'], 'REVIEW_REQUIRED')
        self.assertEqual(validate_output(spec, 'This is a sufficiently long placeholder, with no measured output.')['status'], 'REVIEW_REQUIRED')

    def test_record_refuses_false_pass_and_preserves_session(self):
        source = self.root.parent / 'failed.txt'
        source.write_text('Pinging 192.168.20.10\nPackets: Sent = 4, Received = 0, Lost = 4\n')
        before = (self.root / 'session.json').read_bytes()
        with self.assertRaises(ValueError):
            lab.record(self.root, 'final.ping-HQ-A', source, 'PASS', 'claimed')
        self.assertEqual(before, (self.root / 'session.json').read_bytes())
        self.assertFalse((self.root / 'evidence/final/ping-HQ-A.txt').exists())
        lab.record(self.root, 'final.ping-HQ-A', source, 'FAIL', '0/4 response')
        row = next(r for r in lab.load(self.root)['checks'] if r['id'] == 'final.ping-HQ-A')
        self.assertEqual(row['status'], 'FAIL')
        self.assertTrue(row['sha256'])

    def test_close_followup_requires_current_retest(self):
        lab.follow_up(self.root, 'prevent-timer', 'operator', '2026-12-20', 'P1', 'R2とR3のタイマーと隣接を再試験する')
        with self.assertRaises(ValueError):
            lab.close_action(self.root, 'prevent-timer', 'final.neighbors-R2')
        spec = self.spec('final.neighbors-R2')
        source = self.root.parent / 'retest.txt'
        source.write_text(test_lab.synthetic_output(spec), encoding='utf-8')
        lab.record(self.root, spec['id'], source, 'PASS', 'synthetic retest')
        lab.close_action(self.root, 'prevent-timer', spec['id'])
        self.assertEqual(lab.load(self.root)['follow_ups'][0]['status'], 'DONE_SELF_REPORTED')
        dest = lab.inside(self.root, spec['file'])
        dest.write_text(dest.read_text() + '\nCHANGED')
        with self.assertRaises(ValueError):
            lab.close_action(self.root, 'prevent-timer', spec['id'])

    def test_hypotheses_appended_without_overwrite(self):
        lab.hypothesis(self.root, 'fault.timers-R2', 'Hello mismatch', '20 sec', 'supported')
        lab.hypothesis(self.root, 'fault.neighbors-R2', 'Link failure', 'Gi up/up', 'refuted')
        data = lab.load(self.root)
        self.assertEqual([r['conclusion'] for r in data['diagnosis_log']], ['supported', 'refuted'])
        with self.assertRaises(ValueError):
            lab.follow_up(self.root, 'bad-date', 'operator', 'yesterday', 'P1', 'retry')
        self.assertEqual(lab.load(self.root)['follow_ups'], [])

    def test_old_v1_and_recorded_hash_roundtrip(self):
        self.fixture.fill_synthetic()
        data = lab.load(self.root)
        del data['diagnosis_log']; del data['follow_ups']
        lab.write_session(self.root, data)
        self.assertEqual(lab.review(self.root)['issues'], [])
        spec = self.spec('final.neighbors-R2')
        src = self.root.parent/'new.txt';src.write_text(test_lab.synthetic_output(spec), encoding='utf-8')
        lab.record(self.root, spec['id'], src, 'PASS', 'synthetic retest', replace=True)
        lab.inside(self.root, spec['file']).write_text(src.read_text()+'\nedited')
        self.assertTrue(any('record後' in i for i in lab.review(self.root)['issues']))

    def test_cli_record_hypothesis_and_report(self):
        script = str(Path(lab.__file__))
        spec = self.spec('fault.timers-R2')
        src = self.root.parent/'timers.txt';src.write_text(test_lab.synthetic_output(spec),encoding='utf-8')
        cmd = [sys.executable, script, 'record', str(self.root), spec['id'], '--input', str(src), '--status', 'PASS', '--note', 'SYNTHETIC TEST ONLY']
        completed = subprocess.run(cmd,capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stderr.decode('utf-8',errors='replace'))
        cmd = [sys.executable, script, 'report', str(self.root), '--out', str(self.root.parent/'report')]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
        manifest = json.loads((self.root.parent/'report/manifest.json').read_text(encoding='utf-8'))
        self.assertFalse(manifest['independent_verification'])
        self.assertEqual(manifest['assertions'][0]['status'], 'PASS')

    def test_cli_redirected_output_is_utf8_with_legacy_encoding(self):
        folder = self.root.parent / 'redirected'
        completed = subprocess.run([sys.executable, str(Path(lab.__file__)), 'init', str(folder)],
            capture_output=True, env={**os.environ, 'PYTHONIOENCODING': 'cp1252'})
        self.assertEqual(completed.returncode, 0, completed.stderr.decode('utf-8', errors='replace'))
        self.assertIn('未実施の作業フォルダー', completed.stdout.decode('utf-8'))

    def test_duplicate_neighbor_tables_rejected(self):
        spec = self.spec('final.neighbors-R1')
        sample = test_lab.synthetic_output(spec)
        self.assertEqual(validate_output(spec, sample + '\n' + sample)['status'], 'REVIEW_REQUIRED')

    def test_multiple_timer_results_and_invalid_dead_rejected(self):
        spec = self.spec('fault.timers-R2')
        sample = test_lab.synthetic_output(spec)
        self.assertEqual(validate_output(spec, sample + '\n' + sample)['status'], 'REVIEW_REQUIRED')
        self.assertEqual(validate_output(spec, sample.replace('Dead 40', 'Dead 10'))['status'], 'FAIL')

    def test_all_route_continuations_checked(self):
        spec = self.spec('failover.route-R1')
        sample = test_lab.synthetic_output(spec)
        sample += '    [110/3] via 10.0.0.10, 00:01:01, Gi0/2\n'
        sample += '    [110/3] via 10.0.0.2, 00:01:01, Gi0/1\n'
        self.assertEqual(validate_output(spec, sample)['status'], 'FAIL')

    def test_trace_extra_hop_and_duplicate_trace_rejected(self):
        spec = self.spec('failover.trace-HQ-A')
        sample = test_lab.synthetic_output(spec)
        extra = sample.replace('4 1 ms 192.168.20.10', '4 1 ms 10.0.0.99\n5 1 ms 192.168.20.10')
        self.assertEqual(validate_output(spec, extra)['status'], 'FAIL')
        self.assertEqual(validate_output(spec, sample + '\n' + sample)['status'], 'REVIEW_REQUIRED')

if __name__ == '__main__':
    unittest.main()
