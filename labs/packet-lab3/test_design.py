"""Simplified trunk model and static checks; no IOS/PT execution."""
import ipaddress
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT/'spec.json').read_text(encoding='utf-8'))

def trunk_vlans(allowed, active, forwarding, link_up=True):
    if not link_up:
        return set()
    return set.intersection(*(set(m[s]) for m in (allowed,active,forwarding) for s in ('SW1','SW2')))

def reachable(a,b,allowed,active=None,forwarding=None,link_up=True):
    x,y=(SPEC['devices'][k] for k in (a,b))
    p,q=(ipaddress.ip_interface(k['ip']) for k in (x,y))
    if x['vlan'] != y['vlan'] or q.ip not in p.network or p.ip not in q.network:
        return False
    if x['switch']==y['switch']:
        return True
    defaults={'SW1':[10,20],'SW2':[10,20]}
    return x['vlan'] in trunk_vlans(allowed,defaults if active is None else active,defaults if forwarding is None else forwarding,link_up)

class Lab3Tests(unittest.TestCase):
    def test_ip_and_vlan_plan(self):
        d=SPEC['devices']
        self.assertEqual(len({ipaddress.ip_interface(x['ip']).ip for x in d.values()}),4)
        for k,x in d.items():
            self.assertEqual(str(ipaddress.ip_interface(x['ip']).network),f'192.168.{x["vlan"]}.0/24')
        self.assertEqual(SPEC['trunk']['native'],1)

    def test_config(self):
        for sw in ('SW1','SW2'):
            cfg=(ROOT/f'{sw}-base.txt').read_text(encoding='utf-8')
            for dev in SPEC['devices'].values():
                if dev['switch']==sw:
                    self.assertIn(f'interface {dev["port"].lower()}\n switchport mode access\n switchport access vlan {dev["vlan"]}',cfg)
            self.assertIn('switchport mode trunk\n switchport trunk native vlan 1\n switchport trunk allowed vlan 10,20',cfg)
            self.assertNotIn('switchport trunk encapsulation',cfg)

    def test_normal_bidirectional(self):
        a=SPEC['trunk']['normal']
        for x,y in [('PC0','PC2'),('PC1','PC3')]:
            self.assertTrue(reachable(x,y,a))
            self.assertTrue(reachable(y,x,a))

    def test_cross_vlan_denied(self):
        for phase in ('normal','fault','restored'):
            self.assertFalse(reachable('PC0','PC1',SPEC['trunk'][phase]))
            self.assertFalse(reachable('PC0','PC3',SPEC['trunk'][phase]))

    def test_one_side_allowed_mismatch(self):
        a=SPEC['trunk']['fault']
        for x,y,want in [('PC0','PC2',True),('PC1','PC3',False)]:
            self.assertEqual(reachable(x,y,a),want)
            self.assertEqual(reachable(y,x,a),want)

    def test_active_and_forwarding_required(self):
        a=SPEC['trunk']['normal']
        reduced={'SW1':[10,20],'SW2':[10]}
        self.assertFalse(reachable('PC1','PC3',a,active=reduced))
        self.assertFalse(reachable('PC1','PC3',a,forwarding=reduced))
        self.assertTrue(reachable('PC0','PC2',a,forwarding=reduced))

    def test_link_down_distinct(self):
        a=SPEC['trunk']['normal']
        self.assertFalse(reachable('PC0','PC2',a,link_up=False))
        self.assertFalse(reachable('PC1','PC3',a,link_up=False))

    def test_exact_restore(self):
        a=SPEC['trunk']['restored']
        self.assertEqual(a,SPEC['trunk']['normal'])
        for x,y in [('PC0','PC2'),('PC1','PC3')]:
            self.assertTrue(reachable(x,y,a))
            self.assertTrue(reachable(y,x,a))

    def test_blank_evidence(self):
        cases=SPEC['cases']
        session=json.loads((ROOT/'session-template.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases),15)
        self.assertEqual(len({c['id'] for c in cases}),15)
        self.assertEqual([r['id'] for r in session['results']],[c['id'] for c in cases])
        self.assertTrue(all(r['status']=='NOT_RUN' and not r['actual'] and not r['evidence'] for r in session['results']))

if __name__ == '__main__':
    unittest.main()
