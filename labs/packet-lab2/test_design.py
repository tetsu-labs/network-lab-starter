"""Static and simplified VLAN reachability checks; not IOS or Packet Tracer."""
import ipaddress
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT/'spec.json').read_text(encoding='utf-8'))

def flood(ingress, membership, forwarding):
    return {p for p, vlan in membership.items()
            if p != ingress and vlan == membership[ingress]
            and p in forwarding} if ingress in forwarding else set()

def direct_reachable(a, b, membership, forwarding):
    src = ipaddress.ip_interface(SPEC['devices'][a]['ip'])
    dst = ipaddress.ip_interface(SPEC['devices'][b]['ip'])
    return (dst.ip in src.network and src.ip in dst.network
            and b in flood(a, membership, forwarding)
            and a in flood(b, membership, forwarding))

class Lab2Tests(unittest.TestCase):
    def test_ip_plan(self):
        a,b = [ipaddress.ip_interface(x['ip']) for x in SPEC['devices'].values()]
        self.assertEqual(a.network,b.network)
        self.assertNotEqual(a.ip,b.ip)
        self.assertTrue(all(x['gateway'] is None for x in SPEC['devices'].values()))
        self.assertEqual(str(a.network),'192.168.10.0/24')

    def test_config_matches_membership(self):
        cfg=(ROOT/'SW1-base.txt').read_text(encoding='utf-8')
        for vlan,name in SPEC['vlans'].items():
            self.assertIn(f'vlan {vlan}\n name {name}',cfg)
        for pc,dev in SPEC['devices'].items():
            vlan=SPEC['phases']['isolated'][pc]
            self.assertIn(f'interface {dev["port"].lower()}\n switchport mode access\n switchport access vlan {vlan}\n no shutdown',cfg)

    def test_isolated_same_subnet(self):
        m=SPEC['phases']['isolated']
        self.assertFalse(direct_reachable('PC0','PC1',m,set(m)))
        self.assertFalse(direct_reachable('PC1','PC0',m,set(m)))

    def test_flood_only_same_vlan(self):
        m={'a':10,'b':20,'c':10,'d':10}
        self.assertEqual(flood('a',m,{'a','b','c'}),{'c'})
        self.assertEqual(flood('b',m,set(m)),set())

    def test_same_vlan_bidirectional(self):
        m=SPEC['phases']['same_vlan']
        self.assertTrue(direct_reachable('PC0','PC1',m,set(m)))
        self.assertTrue(direct_reachable('PC1','PC0',m,set(m)))

    def test_restore_isolation(self):
        m=SPEC['phases']['restored']
        self.assertEqual(m,SPEC['phases']['isolated'])
        self.assertFalse(direct_reachable('PC0','PC1',m,set(m)))
        self.assertFalse(direct_reachable('PC1','PC0',m,set(m)))

    def test_link_down_does_not_mimic_vlan_pass(self):
        m=SPEC['phases']['same_vlan']
        self.assertFalse(direct_reachable('PC0','PC1',m,{'PC0'}))

    def test_blank_evidence(self):
        cases=SPEC['cases']
        session=json.loads((ROOT/'session-template.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases),12)
        self.assertEqual(len({c['id'] for c in cases}),12)
        self.assertEqual([r['id'] for r in session['results']],[c['id'] for c in cases])
        self.assertTrue(all(r['status']=='NOT_RUN' and not r['actual'] and not r['evidence'] for r in session['results']))

if __name__ == '__main__':
    unittest.main()
