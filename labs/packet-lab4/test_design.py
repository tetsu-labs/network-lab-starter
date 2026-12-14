"""Static/model tests, not Packet Tracer execution."""
import copy
import ipaddress
import json
from pathlib import Path
import unittest
from model import tree
ROOT=Path(__file__).resolve().parent
SPEC=json.loads((ROOT/'spec.json').read_text(encoding='utf-8'))

class Lab4Tests(unittest.TestCase):
    def state(self,down=(),bridges=None):
        return tree(bridges or SPEC['bridges'],SPEC['links'],down)
    def test_topology_and_ips(self):
        self.assertEqual(len(SPEC['links']),3)
        self.assertEqual(len({(l[k],l[k+'p']) for l in SPEC['links'] for k in ('a','b')}),6)
        ips=[ipaddress.ip_interface(p['ip']) for p in SPEC['pcs'].values()]
        self.assertEqual(ips[0].network,ips[1].network)
        self.assertNotEqual(ips[0].ip,ips[1].ip)
    def test_config(self):
        for sw in SPEC['bridges']:
            cfg=(ROOT/f'{sw}-base.txt').read_text(encoding='utf-8')
            self.assertIn('switchport access vlan 1',cfg)
            self.assertEqual('spanning-tree vlan 1 root primary' in cfg,sw=='SW1')
            self.assertNotIn('no spanning-tree',cfg)
    def test_root_selection(self):
        root,d,p,r,f=self.state()
        self.assertEqual(root,'SW1')
        self.assertEqual(d,{'SW1':0,'SW2':4,'SW3':4})
    def test_direct_root_ports(self):
        _,_,p,r,_=self.state()
        self.assertEqual(p,{'SW2':'SW1','SW3':'SW1'})
        self.assertEqual(r[('L12','SW2')],'ROOT')
        self.assertEqual(r[('L31','SW3')],'ROOT')
    def test_alternate_and_tree(self):
        _,_,_,r,f=self.state()
        self.assertEqual(r[('L23','SW2')],'DESG')
        self.assertEqual(r[('L23','SW3')],'ALTN')
        self.assertEqual(f,{'L12','L31'})
    def test_mac_tiebreak_not_fixed_port(self):
        b=copy.deepcopy(SPEC['bridges'])
        b['SW2']['mac'],b['SW3']['mac']=b['SW3']['mac'],b['SW2']['mac']
        _,_,_,r,f=self.state(bridges=b)
        self.assertEqual(r[('L23','SW2')],'ALTN')
        self.assertEqual(r[('L23','SW3')],'DESG')
        self.assertEqual(f,{'L12','L31'})
    def test_root_link_failure(self):
        root,d,p,r,f=self.state(('L31',))
        self.assertEqual(root,'SW1')
        self.assertEqual(p['SW3'],'SW2')
        self.assertEqual(d['SW3'],8)
        self.assertEqual(f,{'L12','L23'})
        self.assertEqual(r[('L23','SW3')],'ROOT')
    def test_restore(self):
        original=self.state()
        self.state(('L31',))
        self.assertEqual(self.state(),original)
    def test_all_single_link_failures(self):
        for l in SPEC['links']:
            _,d,_,_,f=self.state((l['id'],))
            self.assertEqual(len(d),3)
            self.assertEqual(len(f),2)
    def test_blank_evidence(self):
        cases=SPEC['cases']
        session=json.loads((ROOT/'session-template.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases),14)
        self.assertEqual(len({c['id'] for c in cases}),14)
        self.assertEqual([r['id'] for r in session['results']],[c['id'] for c in cases])
        self.assertTrue(all(r['status']=='NOT_RUN' and not r['actual'] and not r['evidence'] for r in session['results']))

if __name__=='__main__': unittest.main()
