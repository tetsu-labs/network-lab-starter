"""Simplified L2 reference model; not a Packet Tracer or IOS emulator."""
from dataclasses import dataclass
import re

BROADCAST = "ff:ff:ff:ff:ff:ff"

@dataclass
class Port:
    vlan: int = 1
    forwarding: bool = True

class LearningSwitch:
    def __init__(self, ports):
        self.ports = dict(ports)
        self.table = {}

    def clear(self):
        self.table.clear()

    def receive(self, ingress, source, destination):
        """Learn unicast source; return eligible egress ports (no timing/ARP model)."""
        source, destination = source.lower(), destination.lower()
        if any(not re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", x) for x in (source,destination)):
            raise ValueError("invalid MAC")
        p = self.ports[ingress]
        if not p.forwarding:
            return set()
        if int(source[:2], 16) & 1:
            raise ValueError("source MAC must be individual")
        self.table[(p.vlan, source)] = ingress
        eligible = {k for k, v in self.ports.items()
                    if k != ingress and v.vlan == p.vlan and v.forwarding}
        if int(destination[:2],16) & 1:
            return eligible
        out = self.table.get((p.vlan,destination))
        if out is None:
            return eligible
        return {out} if out in eligible else set()

    def set_forwarding(self, port, enabled):
        self.ports[port].forwarding = enabled
        if not enabled:
            self.table = {k:v for k,v in self.table.items() if v != port}
