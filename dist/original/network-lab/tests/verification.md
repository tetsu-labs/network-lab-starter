# Verification and fault-injection worksheet

**Execution status:** NOT RUN. Expected results below are hypotheses. Record actual commands, observations and screenshots after using Packet Tracer.

## Baseline

| Test | Where | Command | Expected | Observed | Pass? |
|---|---|---|---|---|---|
| Interfaces up | Each router | `show ip interface brief` | Gi0/0—Gi0/2 up/up | Not run | — |
| OSPF neighbors | Each router | `show ip ospf neighbor` | Two FULL neighbors | Not run | — |
| Learned routes | R1 | `show ip route ospf` | 192.168.20.0/24, 192.168.30.0/24 | Not run | — |
| Inter-site allowed | PC-HQ | `ping 192.168.20.10` | Reply | Not run | — |
| Inter-site allowed | PC-B | `ping 192.168.20.10` | Reply | Not run | — |
| ACL denied | PC-B | `ping 192.168.10.10` | Timed out | Not run | — |
| ACL counters | R3 | `show access-lists BRANCHB-IN` | Deny counter increases after blocked ping | Not run | — |

## Fault A: redundant route
1. From PC-HQ ping `192.168.20.10` and note success.
2. On R1: `configure terminal` → `interface GigabitEthernet0/1` → `shutdown`.
3. Check `show ip ospf neighbor`, `show ip route 192.168.20.0`, and ping again **after OSPF convergence**.
4. Expected: traffic can route R1→R3→R2. Transient ping loss during convergence is possible.
5. Restore R1 Gi0/1 with `no shutdown`, document recovery.

## Fault B: OSPF mismatch
1. Save current configs and baseline.
2. On R2 Gi0/2 temporarily set `ip ospf hello-interval 20` (default on typical broadcast links is 10).
3. Inspect `show ip ospf neighbor`, `show ip ospf interface GigabitEthernet0/2`.
4. Expected: R2—R3 adjacency may drop due to hello interval mismatch; other links keep the network connected.
5. Restore `ip ospf hello-interval 10` and re-check adjacency.

## Evidence checklist
- [ ] Packet Tracer `.pkt` saved
- [ ] Topology screenshot with device and port names visible
- [ ] `show ip ospf neighbor` (each router)
- [ ] `show ip route` before and after link outage
- [ ] Allowed and blocked ping evidence
- [ ] `show access-lists` hit counters
- [ ] Fault introduction and recovery transcript
- [ ] Test date, Packet Tracer version, limitations and actual results

**Do not commit private credentials or unrelated network details.**
