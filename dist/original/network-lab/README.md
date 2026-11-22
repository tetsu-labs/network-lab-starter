# Three-site Enterprise Network Lab (Packet Tracer)

> **Status: Design/configuration templates only.** No Packet Tracer simulation has yet been executed, and no `.pkt` topology file is included. Test outcomes are **expected**, not observed. Replace with real test evidence after running the lab.

## Objective
Create a three-site routed network with OSPF area 0, redundant inter-site links, and an ingress ACL restricting Branch B access to HQ. This small lab is designed to document practical network configuration and troubleshooting for job applications.

## Logical diagram

![Network topology](docs/topology.svg)

### Devices
- 3 x Cisco 2911 routers (R1 HQ, R2 Branch A, R3 Branch B)
- 3 x Cisco 2960 switches
- 3 x PCs (one at each site)
- Copper straight-through cabling (Packet Tracer auto cable selection may also be used)

> Cisco 2911 interface names may differ depending on model/module. Check `show ip interface brief` before pasting a config.

## Address plan

| Segment | CIDR | Interface / Endpoint |
|---|---|---|
| HQ LAN | 192.168.10.0/24 | R1 Gi0/0 = 192.168.10.1; PC-HQ = 192.168.10.10 |
| Branch A LAN | 192.168.20.0/24 | R2 Gi0/0 = 192.168.20.1; PC-A = 192.168.20.10 |
| Branch B LAN | 192.168.30.0/24 | R3 Gi0/0 = 192.168.30.1; PC-B = 192.168.30.10 |
| R1—R2 | 10.0.0.0/30 | R1 Gi0/1 = .1; R2 Gi0/1 = .2 |
| R2—R3 | 10.0.0.4/30 | R2 Gi0/2 = .5; R3 Gi0/2 = .6 |
| R1—R3 | 10.0.0.8/30 | R1 Gi0/2 = .9; R3 Gi0/1 = .10 |

PC default gateways are the respective router LAN addresses; subnet mask `255.255.255.0`.

## Build procedure
1. In Packet Tracer, place three **2911 routers**, three **2960 switches**, and three **PCs**.
2. Connect each router `Gi0/0` to a switch, and each switch to its PC.
3. Connect inter-router GigabitEthernet links as shown in the diagram and address plan.
4. Open each router CLI and enter the corresponding `configs/*.txt` commands.
5. Set each PC IPv4 address, /24 mask and default gateway using **Desktop → IP Configuration**.
6. Wait for OSPF neighbors to establish. Run the commands in `tests/verification.md`.
7. Record **observed** output/screenshots in `evidence/` (create the folder yourself). Clearly mark pass/fail, date, and software version.
8. Test a link outage, capture changes in OSPF neighbor state and routing table, restore the link, and document findings.

## Acceptance criteria (not yet verified)
- Each router has two OSPF neighbors under normal operation.
- HQ and Branch A PCs can ping each other.
- Branch B PC can ping Branch A PC but cannot reach the HQ LAN.
- After disabling the direct R1—R2 link, HQ and Branch A retain connectivity through R3 (provided no other failure occurs).
- A configuration-error exercise documents diagnosis, corrective action and recovery evidence.

## Important limitations
- The ACL blocks **traffic originating from the Branch B LAN toward the HQ LAN**; it does **not** provide a stateful firewall or guarantee bidirectional isolation.
- There is no internet/ISP/NAT, DHCP, VLAN segmentation, or authentication in this first version.
- The `.pkt` file must be created and saved in Packet Tracer; text configuration alone cannot encode its GUI topology.
- Do not describe unexecuted tests as successful.

## Project layout
```text
configs/                 Cisco IOS-style configuration templates
docs/topology.svg        Logical diagram
tests/verification.md    Test and failure-injection procedures
README.md                Design and build instructions
```

## Next iterations
- Add VLAN 10/20 + router-on-a-stick, DHCP pools, ACL test cases and NAT with an ISP node.
- Rebuild a subset in CML-Free for closer-to-IOS behavioral verification.
- Store sanitized `show` output and `ping` results to support portfolio claims.
