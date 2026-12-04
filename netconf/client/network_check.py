#!/usr/bin/env python3
"""Network consistency checker for the O-RAN NETCONF lab.

Connects with NETCONF to the O-DU, O-CU-CP and O-CU-UP through the FQDN of
their Services, reads the running configuration of their interfaces and
checks that both ends of every link (F1 midhaul, backhaul) are consistent.
The fronthaul has only one NETCONF end (the O-RU is not a NETCONF device):
its address is only checked against the expected network.

Usage (inside the netconf-client container):
  network-check                              # components installed with Helm
  network-check --prefix bologna-            # components created by the operator
  network-check --prefix bologna- --interval 10   # repeat every 10 seconds
"""
import argparse
import ipaddress
import socket
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional

from lxml import etree
from ncclient import manager

NS_IF = "urn:ietf:params:xml:ns:yang:ietf-interfaces"
NS_IP = "urn:ietf:params:xml:ns:yang:ietf-ip"

COMPONENTS = ["o-du", "o-cu-cp", "o-cu-up"]

# (name, component1, interface1, component2, interface2, expected network)
# component2 None: the other end is not a NETCONF device (O-RU, core network)
LINKS = [
    ("Fronthaul (O-DU <-> O-RU)",         "o-du",    "fh",         None,      None,         "10.0.0.0/24"),
    ("F1 midhaul (O-DU <-> O-CU-CP)",     "o-du",    "f1-midhaul", "o-cu-cp", "f1-midhaul", "10.0.1.0/24"),
    ("F1 midhaul (O-DU <-> O-CU-UP)",     "o-du",    "f1-midhaul", "o-cu-up", "f1-midhaul", "10.0.1.0/24"),
    ("F1 midhaul (O-CU-CP <-> O-CU-UP)",  "o-cu-cp", "f1-midhaul", "o-cu-up", "f1-midhaul", "10.0.1.0/24"),
    ("Backhaul (O-CU-CP <-> O-CU-UP)",    "o-cu-cp", "backhaul",   "o-cu-up", "backhaul",   "10.0.2.0/24"),
]


@dataclass
class Interface:
    name: str
    description: str = ""
    enabled: bool = False
    ip: Optional[str] = None
    prefix: Optional[int] = None

    @property
    def address(self):
        return ipaddress.ip_interface(f"{self.ip}/{self.prefix}") if self.ip else None


@dataclass
class Component:
    name: str
    fqdn: str
    service_ip: Optional[str] = None
    error: Optional[str] = None
    interfaces: Dict[str, Interface] = field(default_factory=dict)


def read_component(comp, port, user, password):
    """Fill comp.interfaces with the running configuration of the component."""
    try:
        comp.service_ip = socket.gethostbyname(comp.fqdn)
    except OSError:
        comp.error = "name not found (wrong FQDN or Service missing?)"
        return
    try:
        with manager.connect(host=comp.fqdn, port=port, username=user, password=password,
                             hostkey_verify=False, look_for_keys=False,
                             allow_agent=False, timeout=10) as conn:
            reply = conn.get_config(source="running",
                                    filter=("subtree", f'<interfaces xmlns="{NS_IF}"/>'))
    except Exception as e:
        comp.error = f"NETCONF error: {e}"
        return
    root = etree.fromstring(reply.data_xml.encode())
    for itf in root.iter(f"{{{NS_IF}}}interface"):
        name = itf.findtext(f"{{{NS_IF}}}name")
        prefix = itf.findtext(f".//{{{NS_IP}}}prefix-length")
        comp.interfaces[name] = Interface(
            name=name,
            description=itf.findtext(f"{{{NS_IF}}}description") or "",
            enabled=(itf.findtext(f"{{{NS_IF}}}enabled") or "").lower() == "true",
            ip=itf.findtext(f".//{{{NS_IP}}}ip"),
            prefix=int(prefix) if prefix else None,
        )


def check_end(components, c1, i1, expected):
    """A link with a single NETCONF end: check only its address."""
    a = components[c1]
    if a.error:
        return "ERROR", "component not reachable"
    itf = a.interfaces.get(i1)
    if not itf:
        return "ERROR", f"{c1}:{i1} not found"
    if not itf.address:
        return "WARN", f"{c1}:{i1} has no IP"
    if str(itf.address.network) != expected:
        return "ERROR", f"{c1}:{i1} is {itf.address}, not in {expected}"
    return "OK", f"{itf.address}"


def check_link(components, c1, i1, c2, i2, expected):
    if c2 is None:
        return check_end(components, c1, i1, expected)
    a, b = components[c1], components[c2]
    if a.error or b.error:
        return "ERROR", "component not reachable"
    itf1, itf2 = a.interfaces.get(i1), b.interfaces.get(i2)
    if not itf1:
        return "ERROR", f"{c1}:{i1} not found"
    if not itf2:
        return "ERROR", f"{c2}:{i2} not found"
    if not itf1.address:
        return "WARN", f"{c1}:{i1} has no IP"
    if not itf2.address:
        return "WARN", f"{c2}:{i2} has no IP"
    if itf1.address.network != itf2.address.network:
        return "ERROR", f"different networks: {itf1.address.network} vs {itf2.address.network}"
    if itf1.ip == itf2.ip:
        return "ERROR", f"same IP address on both ends: {itf1.ip}"
    if str(itf1.address.network) != expected:
        return "WARN", f"network {itf1.address.network}, expected {expected}"
    return "OK", f"{itf1.address} <-> {itf2.address}"


def run_check(args):
    components = {}
    for name in COMPONENTS:
        fqdn = f"{args.prefix}{name}.{args.namespace}.svc.cluster.local"
        comp = Component(name=name, fqdn=fqdn)
        read_component(comp, args.port, args.user, args.password)
        components[name] = comp

    print("=" * 88)
    print(f"Network check - {datetime.now():%Y-%m-%d %H:%M:%S} - namespace {args.namespace}")
    print("=" * 88)

    print("Components:")
    for comp in components.values():
        state = comp.error or f"connected ({comp.service_ip}), {len(comp.interfaces)} interfaces"
        mark = "x" if comp.error else "v"
        print(f"  [{mark}] {comp.fqdn:50} {state}")
    print()

    print("Links:")
    all_ok = True
    for name, c1, i1, c2, i2, expected in LINKS:
        status, details = check_link(components, c1, i1, c2, i2, expected)
        all_ok &= status == "OK"
        print(f"  {name:34} {status:6} {details}")
    print()

    print("Interfaces:")
    for comp in components.values():
        if comp.error:
            continue
        print(f"  {comp.name}:")
        for itf in sorted(comp.interfaces.values(), key=lambda i: i.name):
            state = "up  " if itf.enabled else "down"
            addr = str(itf.address) if itf.address else "no IP"
            print(f"    {itf.name:10} {state} {addr:18} {itf.description}")
    print()
    return all_ok


def main():
    parser = argparse.ArgumentParser(description="Check the O-RAN NETCONF lab network.")
    parser.add_argument("--namespace", default="ran",
                        help="namespace of the components (default: ran)")
    parser.add_argument("--prefix", default="",
                        help="prefix of the Service names, e.g. 'bologna-' for a GNodeB "
                             "named bologna (default: none)")
    parser.add_argument("--interval", type=int, default=0,
                        help="repeat the check every N seconds (default: run once)")
    parser.add_argument("--port", type=int, default=830)
    parser.add_argument("--user", default="admin")
    parser.add_argument("--password", default="admin")
    args = parser.parse_args()
    sys.stdout.reconfigure(line_buffering=True)  # print each line immediately

    if not args.interval:
        sys.exit(0 if run_check(args) else 1)
    try:
        while True:
            run_check(args)
            print(f"Next check in {args.interval} seconds (Ctrl+C to stop)\n")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
