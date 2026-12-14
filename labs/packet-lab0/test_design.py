"""Static validation only. Does not run Cisco IOS or Packet Tracer."""
import ipaddress as ip
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / 'spec.json').read_text(encoding='utf-8'))

def router_interfaces():
    return {k: ip.ip_interface(v) for k, v in SPEC['devices']['R1'].items()}

def connected(up):
    return {v.network for k, v in router_interfaces().items() if k in up}

def predicted_reachability(source, destination, up):
    """Simplified connected-route model: no ACL/NAT, links and ARP assumed healthy."""
    interfaces = router_interfaces()
    endpoint = ip.ip_interface(SPEC['devices'][source]['ipv4'])
    gw = ip.ip_address(SPEC['devices'][source]['gateway'])
    target = ip.ip_address(destination)
    ingress = next((k for k, v in interfaces.items() if v.ip == gw and v.network == endpoint.network), None)
    if ingress not in up:
        return False
    return any(target in n for n in connected(up))

class Lab0StaticTests(unittest.TestCase):
    def test_subnets(self):
        a,b = router_interfaces().values()
        self.assertFalse(a.network.overlaps(b.network))
        self.assertEqual(str(a.network), '192.168.10.0/24')
        self.assertEqual(str(b.network), '192.168.20.0/24')

    def test_endpoints(self):
        for name, interface in zip(('PC0','Server0'), router_interfaces().values()):
            endpoint = ip.ip_interface(SPEC['devices'][name]['ipv4'])
            self.assertEqual(endpoint.network, interface.network)
            self.assertIn(endpoint.ip, endpoint.network.hosts())
            self.assertNotEqual(endpoint.ip, interface.ip)
            self.assertEqual(ip.ip_address(SPEC['devices'][name]['gateway']), interface.ip)

    def test_normal_fault_recovery_model(self):
        both = {'g0/0','g0/1'}
        fault = {'g0/0'}
        self.assertEqual(len(connected(both)), 2)
        self.assertTrue(predicted_reachability('PC0','192.168.10.1',both))
        self.assertTrue(predicted_reachability('PC0','192.168.20.10',both))
        self.assertTrue(predicted_reachability('Server0','192.168.10.10',both))
        self.assertEqual(connected(fault), {ip.ip_network('192.168.10.0/24')})
        self.assertTrue(predicted_reachability('PC0','192.168.10.1',fault))
        self.assertFalse(predicted_reachability('PC0','192.168.20.10',fault))
        self.assertTrue(predicted_reachability('PC0','192.168.20.10',both))
        self.assertTrue(predicted_reachability('Server0','192.168.10.10',both))

    def test_dhcp_pool(self):
        d = SPEC['dhcp']
        network = ip.ip_network(d['network'])
        lo,hi = map(ip.ip_address,d['excluded'])
        eligible = [h for h in network.hosts() if not lo <= h <= hi]
        self.assertEqual(len(eligible),234)
        self.assertEqual(str(eligible[0]),d['first'])
        self.assertEqual(str(eligible[-1]),d['last'])
        self.assertNotIn(ip.ip_address(d['gateway']),eligible)
        self.assertNotIn(ip.ip_interface(SPEC['devices']['PC0']['ipv4']).ip,eligible)
        self.assertEqual(ip.ip_address(d['dns']),ip.ip_interface(SPEC['devices']['Server0']['ipv4']).ip)

    def test_config_matches_spec(self):
        cfg = (ROOT / 'R1-base.txt').read_text(encoding='utf-8')
        for k,v in router_interfaces().items():
            self.assertIn(f'interface {k}\n ip address {v.ip} {v.netmask}\n no shutdown',cfg)
        dhcp = (ROOT / 'R1-dhcp.txt').read_text(encoding='utf-8')
        d=SPEC['dhcp']
        n=ip.ip_network(d['network'])
        for line in [f'ip dhcp excluded-address {" ".join(d["excluded"])}',f'network {n.network_address} {n.netmask}',f'default-router {d["gateway"]}',f'dns-server {d["dns"]}']:
            self.assertIn(line,dhcp)

    def test_cases_and_blank_evidence(self):
        cases=SPEC['cases']
        self.assertEqual(len(cases),14)
        self.assertEqual(len({c['id'] for c in cases}),len(cases))
        self.assertEqual({c['phase'] for c in cases},{'normal','fault','recovery','dhcp_dns'})
        evidence=json.loads((ROOT/'session-template.json').read_text(encoding='utf-8'))
        self.assertEqual([x['id'] for x in evidence['results']],[x['id'] for x in cases])
        self.assertTrue(all(x['status']=='NOT_RUN' and not x['actual'] and not x['evidence'] for x in evidence['results']))

if __name__ == '__main__':
    unittest.main()
