"""Static assertions and a simplified learning-switch model only."""
import ipaddress
import json
from pathlib import Path
import unittest
from model import LearningSwitch, Port, BROADCAST

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / 'spec.json').read_text(encoding='utf-8'))
A = '02:00:00:00:00:01'
B = '02:00:00:00:00:02'
C = '02:00:00:00:00:03'

class Lab1Tests(unittest.TestCase):
    def setUp(self):
        self.sw = LearningSwitch({'p1':Port(), 'p2':Port(), 'p3':Port(), 'other':Port(vlan=20), 'blocked':Port(forwarding=False)})

    def test_address_plan_and_config(self):
        endpoints = [ipaddress.ip_interface(p['ipv4']) for p in SPEC['devices'].values()]
        self.assertEqual({str(p.network) for p in endpoints}, {'192.168.1.0/24'})
        self.assertEqual(len({p.ip for p in endpoints}), 3)
        self.assertTrue(all(p['gateway'] is None for p in SPEC['devices'].values()))
        self.assertEqual(len({p['port'] for p in SPEC['devices'].values()}), 3)
        self.assertTrue(SPEC['devices']['PC2']['optional'])
        cfg = (ROOT/'SW1-base.txt').read_text(encoding='utf-8')
        self.assertIn('interface range fa0/1 - 2', cfg)
        self.assertIn('switchport access vlan 1', cfg)

    def test_source_not_destination_learning(self):
        self.assertEqual(self.sw.receive('p1',A,B),{'p2','p3'})
        self.assertEqual(self.sw.table,{(1,A):'p1'})

    def test_broadcast_and_known_unicast(self):
        self.assertEqual(self.sw.receive('p1',A,BROADCAST),{'p2','p3'})
        self.assertEqual(self.sw.receive('p2',B,A),{'p1'})
        self.assertEqual(self.sw.receive('p1',A,B),{'p2'})

    def test_clear_table_does_not_change_separate_host_arp(self):
        host_arp={'192.168.1.20':B}
        self.sw.receive('p2',B,A)
        self.sw.clear()
        self.assertEqual(self.sw.table,{})
        self.assertEqual(host_arp['192.168.1.20'],B)
        self.assertEqual(self.sw.receive('p1',A,host_arp['192.168.1.20']),{'p2','p3'})
        self.sw.receive('p2',B,A)
        self.assertEqual(self.sw.receive('p1',A,B),{'p2'})

    def test_vlan_and_stp_eligibility(self):
        self.sw.receive('other',B,A)
        self.assertEqual(self.sw.receive('p1',A,B),{'p2','p3'})
        self.assertEqual(self.sw.receive('blocked',C,A),set())
        self.assertNotIn((1,C),self.sw.table)

    def test_same_ingress_filtering(self):
        self.sw.receive('p1',B,A)
        self.assertEqual(self.sw.receive('p1',A,B),set())

    def test_port_failure_and_recovery(self):
        self.sw.receive('p2',B,A)
        self.sw.set_forwarding('p2',False)
        self.assertNotIn((1,B),self.sw.table)
        self.assertNotIn('p2',self.sw.receive('p1',A,B))
        self.assertEqual(self.sw.receive('p2',B,A),set())
        self.sw.set_forwarding('p2',True)
        self.sw.receive('p2',B,A)
        self.assertEqual(self.sw.receive('p1',A,B),{'p2'})

    def test_evidence_template_not_run(self):
        cases = SPEC['cases']
        session = json.loads((ROOT/'session-template.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases),13)
        self.assertEqual(len({c['id'] for c in cases}),13)
        self.assertEqual([r['id'] for r in session['results']],[c['id'] for c in cases])
        self.assertTrue(all(r['status']=='NOT_RUN' and not r['actual'] and not r['evidence'] for r in session['results']))

if __name__ == '__main__':
    unittest.main()
