"""RAN operator.

For every `GNodeB` custom resource it:
  - creates one Multus NetworkAttachmentDefinition per link (fh, f1-midhaul,
    backhaul): a Linux bridge that connects the components with that interface.
    f1-midhaul is private to the gNodeB; fh and backhaul are shared with the
    simulated O-RU and core network, installed (and configured) by the Helm chart
  - deploys one simulated O-RAN NETCONF device (O-DU, O-CU-CP, O-CU-UP)
    per entry of spec.devices (ConfigMaps with YANG modules and startup
    config, Deployment, Service). Multus adds the interfaces to the pod, with
    the addresses of the resource; when an address changes the pod is restarted
  - connects to each device with NETCONF and configures the IPv4 address of
    its interfaces as described in the resource
  - every 20 seconds reads the configuration back and fixes any difference
    (device restarted, address changed by hand, resource edited). A NETCONF
    configuration changed by somebody else is a "drift": it is logged as WARN,
    shown in status.drift, and the right configuration is sent again
  - does nothing while spec.paused is true
"""
import hashlib
import ipaddress
import json
import logging
import pathlib
import threading

import kopf
import kubernetes.client as k8s
from kubernetes.client.rest import ApiException
from lxml import etree
from ncclient import manager

GROUP, VERSION, PLURAL = "unibo.it", "v1", "gnodebs"
NAD_GROUP, NAD_VERSION, NAD_PLURAL = "k8s.cni.cncf.io", "v1", "network-attachment-definitions"
NETWORKS_ANNOTATION = "k8s.v1.cni.cncf.io/networks"

DEVICE_IMAGE = "ghcr.io/notconf/notconf:14265929521"
TOOLS_IMAGE = "busybox:1.37"
NETCONF_PORT = 830
# Links that leave the gNodeB: they use a fixed bridge, the same one used by the
# O-RU and the core network of the Helm chart (templates/ran-endpoints.yaml).
# Every other link gets its own bridge for each GNodeB.
SHARED_BRIDGES = {"fh": "ran-fh", "backhaul": "ran-backhaul"}
TIMER_INTERVAL = 20  # seconds between two periodic checks
NETCONF_USER = NETCONF_PASSWORD = "admin"

FILES = pathlib.Path(__file__).parent / "files"
NS_IF = "urn:ietf:params:xml:ns:yang:ietf-interfaces"
NS_IP = "urn:ietf:params:xml:ns:yang:ietf-ip"
NS_NC = "urn:ietf:params:xml:ns:netconf:base:1.0"


# ---------------------------------------------------------------- helpers
def labels_for(network, device):
    return {"app": "netconf-device", "network": network, "device": device}


def known_interfaces(device):
    """Interfaces of a device type, from its startup configuration."""
    root = etree.parse(str(FILES / "startup" / f"{device}.xml"))
    return {n.text for n in root.iter(f"{{{NS_IF}}}name")}


# ------------------------------------------------------------- manifests
def yang_configmap(network, namespace):
    # ConfigMap keys cannot contain "@": the init container puts it back.
    data = {f.name.replace("@", "__at__"): f.read_text()
            for f in sorted((FILES / "yang").iterdir())}
    return {"metadata": {"name": f"{network}-yang-modules", "namespace": namespace},
            "data": data}


def startup_configmap(network, device, namespace):
    xml = (FILES / "startup" / f"{device}.xml").read_text()
    return {"metadata": {"name": f"{network}-{device}-startup", "namespace": namespace},
            "data": {f"{device}-config.xml": xml}}


def link_network(network, link, namespace):
    """Multus NetworkAttachmentDefinition: a Linux bridge for one link.

    All the components with an interface named `link` are attached to it.
    The addresses are given per pod (annotation), so IPAM is "static".
    """
    bridge = SHARED_BRIDGES.get(link)
    if not bridge:
        # Linux bridge names are 15 characters at most: use a short hash.
        bridge = "gnb" + hashlib.sha1(f"{namespace}/{network}/{link}".encode()).hexdigest()[:10]
    config = {"cniVersion": "0.3.1", "type": "bridge", "bridge": bridge,
              "ipam": {"type": "static"}}
    return {
        "apiVersion": f"{NAD_GROUP}/{NAD_VERSION}",
        "kind": "NetworkAttachmentDefinition",
        "metadata": {"name": f"{network}-{link}", "namespace": namespace,
                     "labels": {"app": "netconf-link", "network": network, "link": link}},
        "spec": {"config": json.dumps(config)},
    }


def networks_annotation(network, interfaces):
    """Tell Multus which interfaces to add to the pod, and with which address."""
    return json.dumps([{"name": f"{network}-{itf['name']}", "interface": itf["name"],
                        "ips": [itf["ipv4"]]}
                       for itf in sorted(interfaces, key=lambda i: i["name"])])


def deployment(network, device, namespace, networks):
    name = f"{network}-{device}"
    labels = labels_for(network, device)
    prepare = ("for f in /src/yang/*; do cp \"$f\" \"/yang-modules/$(basename \"$f\" "
               "| sed 's/__at__/@/')\"; done; "
               "mkdir -p /yang-modules/startup && cp /src/startup/* /yang-modules/startup/")
    return {
        "metadata": {"name": name, "namespace": namespace, "labels": labels},
        "spec": {
            "replicas": 1,
            # Stop the old pod before starting the new one: two pods with the
            # same addresses must never be on the same link.
            "strategy": {"type": "Recreate"},
            "selector": {"matchLabels": labels},
            "template": {
                "metadata": {"labels": labels,
                             "annotations": {NETWORKS_ANNOTATION: networks}},
                "spec": {
                    "terminationGracePeriodSeconds": 5,
                    "initContainers": [{
                        "name": "prepare-yang",
                        "image": TOOLS_IMAGE,
                        "command": ["sh", "-c", prepare],
                        "volumeMounts": [
                            {"name": "yang-src", "mountPath": "/src/yang"},
                            {"name": "startup-src", "mountPath": "/src/startup"},
                            {"name": "yang", "mountPath": "/yang-modules"},
                        ],
                    }],
                    "containers": [{
                        "name": "netconf",
                        "image": DEVICE_IMAGE,
                        "ports": [{"name": "netconf", "containerPort": NETCONF_PORT}],
                        "readinessProbe": {"tcpSocket": {"port": NETCONF_PORT},
                                           "periodSeconds": 3},
                        "volumeMounts": [{"name": "yang", "mountPath": "/yang-modules"}],
                    }],
                    "volumes": [
                        {"name": "yang-src",
                         "configMap": {"name": f"{network}-yang-modules"}},
                        {"name": "startup-src",
                         "configMap": {"name": f"{network}-{device}-startup"}},
                        {"name": "yang", "emptyDir": {}},
                    ],
                },
            },
        },
    }


def service(network, device, namespace):
    return {
        "metadata": {"name": f"{network}-{device}", "namespace": namespace,
                     "labels": labels_for(network, device)},
        "spec": {"selector": labels_for(network, device),
                 "ports": [{"name": "netconf", "port": NETCONF_PORT,
                            "targetPort": NETCONF_PORT}]},
    }


# -------------------------------------------------------------- NETCONF
def desired_addresses(interfaces):
    """[{name: fh, ipv4: 10.0.0.1/24}] -> {"fh": ("10.0.0.1", 24)}"""
    result = {}
    for itf in interfaces:
        addr = ipaddress.ip_interface(itf["ipv4"])
        result[itf["name"]] = (str(addr.ip), addr.network.prefixlen)
    return result


def read_addresses(conn):
    """Return {"fh": {("10.0.0.1", 24)}, ...} from the running datastore."""
    flt = f'<interfaces xmlns="{NS_IF}"/>'
    reply = conn.get_config(source="running", filter=("subtree", flt))
    root = etree.fromstring(reply.data_xml.encode())
    current = {}
    for itf in root.iter(f"{{{NS_IF}}}interface"):
        name = itf.findtext(f"{{{NS_IF}}}name")
        addrs = set()
        for a in itf.iter(f"{{{NS_IP}}}address"):
            addrs.add((a.findtext(f"{{{NS_IP}}}ip"),
                       int(a.findtext(f"{{{NS_IP}}}prefix-length"))))
        current[name] = addrs
    return current


def config_xml(changes):
    interfaces = "".join(f"""
    <interface>
      <name>{name}</name>
      <ipv4 xmlns="{NS_IP}" nc:operation="replace">
        <enabled>true</enabled>
        <address><ip>{ip}</ip><prefix-length>{prefix}</prefix-length></address>
      </ipv4>
    </interface>""" for name, (ip, prefix) in changes.items())
    return (f'<config xmlns="{NS_NC}" xmlns:nc="{NS_NC}">'
            f'<interfaces xmlns="{NS_IF}">{interfaces}</interfaces></config>')


def netconf_session(host):
    return manager.connect(host=host, port=NETCONF_PORT, username=NETCONF_USER,
                           password=NETCONF_PASSWORD, hostkey_verify=False,
                           look_for_keys=False, allow_agent=False, timeout=10)


def fmt(addrs):
    """{("10.0.0.1", 24)} -> "10.0.0.1/24", set() -> "no IP" """
    return ", ".join(f"{ip}/{prefix}" for ip, prefix in sorted(addrs)) or "no IP"


def fmt_networks(annotation):
    """Multus annotation -> "f1-midhaul=10.0.1.1/24, fh=10.0.0.1/24" """
    try:
        return ", ".join(f"{n['interface']}={' '.join(n['ips'])}"
                         for n in json.loads(annotation)) or "no interfaces"
    except (TypeError, ValueError, KeyError):
        return f"an unreadable annotation ({annotation})"


# ----------------------------------------------------------------- logs
# The operator prints one block of lines per reconciliation cycle, with the
# steps of the control loop:
#   WATCH    Kubernetes notifies the operator that a GNodeB changed
#   TRIGGER  why this cycle runs: an event (create, update, resume) or the timer
#   DESIRED  what the GNodeB asks for (spec)
#   OBSERVE  what really exists (Kubernetes objects, NETCONF configuration)
#   DIFF     differences between desired and observed state
#   WARN     NETCONF drift: somebody changed the configuration of a device
#   ACT      what the operator does to remove the differences
#   STATUS   what it writes back in the GNodeB (status)
LOG = logging.getLogger("gnodeb")
_cycles = {}
_locks = {}
_guard = threading.Lock()
_generations = {}


class Cycle:
    def __init__(self, namespace, name, trigger):
        key = (namespace, name)
        self.prefix = f"[{namespace}/{name}]"
        self.number = _cycles[key] = _cycles.get(key, 0) + 1
        self.actions = 0
        LOG.info(f"{self.prefix} ===== reconciliation cycle #{self.number} =====")
        self.log("TRIGGER", trigger)

    def log(self, step, message, level=logging.INFO):
        if step == "ACT":
            self.actions += 1
        LOG.log(level, f"{self.prefix} #{self.number:<4} {step:<8} {message}")

    def end(self):
        LOG.info(f"{self.prefix} ===== end of cycle #{self.number}: "
                 f"{self.actions or 'no'} action(s) =====")


def lock_for(namespace, name):
    # One cycle at a time for each GNodeB: the timer and the events never overlap.
    with _guard:
        return _locks.setdefault((namespace, name), threading.Lock())


# ------------------------------------------------------------- handlers
@kopf.on.startup()
def setup_logs(settings, **_):
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S"))
    LOG.addHandler(handler)
    LOG.setLevel(logging.INFO)
    LOG.propagate = False
    # Keep only warnings and errors from the framework and the NETCONF library.
    for other in ("kopf", "ncclient", "paramiko"):
        logging.getLogger(other).setLevel(logging.WARNING)
    # Our messages go to the log only, not to the Kubernetes events.
    settings.posting.enabled = False
    LOG.info(f"operator started: watching {PLURAL}.{GROUP} in all namespaces, "
             f"timer every {TIMER_INTERVAL} s")


@kopf.on.event(GROUP, VERSION, PLURAL)
def watch(event, body, name, namespace, **_):
    """Log the notifications sent by the API server (the watch)."""
    key = (namespace, name)
    kind = event.get("type") or "EXISTING"   # no type: listed when the operator starts
    generation = body.get("metadata", {}).get("generation")
    if kind == "DELETED":
        _generations.pop(key, None)
        LOG.info(f"[{namespace}/{name}]       WATCH    event DELETED: the GNodeB is gone")
        return
    # Changes of status or annotations (written by the operator itself) do not
    # change the generation: only changes of the spec are shown.
    if _generations.get(key) == generation:
        return
    _generations[key] = generation
    if body.get("metadata", {}).get("deletionTimestamp"):
        what = "deletion requested"
    elif kind == "EXISTING":
        what = "found when the operator started"
    else:
        what = "the spec is new or changed"
    LOG.info(f"[{namespace}/{name}]       WATCH    event {kind}: generation {generation} ({what})")


@kopf.on.create(GROUP, VERSION, PLURAL)
def on_create(**kwargs):
    reconcile("event: GNodeB created", **kwargs)


@kopf.on.update(GROUP, VERSION, PLURAL)
def on_update(**kwargs):
    reconcile("event: GNodeB spec changed", **kwargs)


@kopf.on.resume(GROUP, VERSION, PLURAL)
def on_resume(**kwargs):
    reconcile("event: operator (re)started, GNodeB already exists", **kwargs)


@kopf.timer(GROUP, VERSION, PLURAL, interval=TIMER_INTERVAL, initial_delay=TIMER_INTERVAL)
def on_timer(**kwargs):
    reconcile(f"timer: periodic check (every {TIMER_INTERVAL} s)", **kwargs)


@kopf.on.delete(GROUP, VERSION, PLURAL)
def on_delete(name, namespace, **_):
    prefix = f"[{namespace}/{name}]      "
    LOG.info(f"{prefix} DELETE   the GNodeB is being deleted (deletionTimestamp is set)")
    LOG.info(f"{prefix} DELETE   the operator removes its finalizer; Kubernetes deletes the "
             f"objects it owns (ownerReferences)")


# ------------------------------------------------------------- reconcile
def reconcile(trigger, name, namespace, body, patch, **_):
    with lock_for(namespace, name):
        # Read the GNodeB again instead of using the copy received with the last
        # notification: right after a change of the CRD that copy can be incomplete.
        try:
            spec = k8s.CustomObjectsApi().get_namespaced_custom_object(
                GROUP, VERSION, namespace, PLURAL, name)["spec"]
        except ApiException as e:
            if e.status == 404:
                return  # deleted in the meantime
            raise
        cycle = Cycle(namespace, name, trigger)
        try:
            phase, configured, drift, report = reconcile_cycle(cycle, spec, name, namespace, body)
        except Exception as e:
            cycle.log("ERROR", f"{e} (kopf retries the cycle)", logging.ERROR)
            cycle.end()
            raise
        patch.status["phase"] = phase
        patch.status["drift"] = drift
        if configured is not None:
            patch.status["configured"] = configured
            patch.status["devices"] = report
        cycle.log("STATUS", f"phase={phase}" + (f", configured={configured}" if configured else "")
                  + f", drift={drift}")
        cycle.end()


def ensure(cycle, kind, name, read, create, namespace, manifest):
    """Create the object if it does not exist. Returns the object."""
    try:
        return read(name, namespace)
    except ApiException as e:
        if e.status != 404:
            raise
    cycle.log("OBSERVE", f"{kind} {name}: missing")
    cycle.log("ACT", f"create {kind} {name}")
    return create(namespace, manifest)


def reconcile_cycle(cycle, spec, name, namespace, body):
    """One pass of the control loop. Returns (phase, configured, drift, report).

    drift: "Yes"      the NETCONF configuration of a device had been changed
           "No"       the configuration of all the devices was read, no drift
           "Unknown"  at least one device could not be checked
    """
    core = k8s.CoreV1Api()
    apps = k8s.AppsV1Api()
    custom = k8s.CustomObjectsApi()

    def owned(manifest):
        # When the GNodeB is deleted, everything it owns is deleted too.
        kopf.adopt(manifest, owner=body)
        return manifest

    # ---- DESIRED: read the GNodeB
    if spec.get("paused", False):
        cycle.log("DESIRED", "paused: true -> maintenance mode")
        cycle.log("DIFF", "not computed: nothing is observed or changed while paused")
        return "Paused", None, "Unknown", None

    devices = spec.get("devices", [])
    links = sorted({itf["name"] for dev in devices for itf in dev.get("interfaces", [])})
    cycle.log("DESIRED", f"{len(devices)} devices ({', '.join(d['name'] for d in devices)}), "
                         f"links: {', '.join(links)}")

    # Requests that cannot be satisfied: every interface must exist on its device type
    report = {}
    for dev in devices:
        available = known_interfaces(dev["name"])
        missing = sorted({itf["name"] for itf in dev.get("interfaces", [])} - available)
        if missing:
            report[dev["name"]] = (f"Error: interface {', '.join(missing)} does not exist on "
                                   f"this device (available: {', '.join(sorted(available))})")
            cycle.log("DIFF", f"{dev['name']}: {report[dev['name']]} -> device skipped",
                      logging.WARNING)
    valid = [dev for dev in devices if dev["name"] not in report]
    links = {itf["name"] for dev in valid for itf in dev.get("interfaces", [])}

    # A skipped device is not changed, but its pod may still be running with
    # the interfaces of the last valid spec: keep the links it already uses,
    # otherwise the pod could not start again (Multus needs them).
    for dev in devices:
        if dev["name"] not in report:
            continue
        try:
            dep = apps.read_namespaced_deployment(f"{name}-{dev['name']}", namespace)
        except ApiException as e:
            if e.status != 404:
                raise
            continue
        used = json.loads((dep.spec.template.metadata.annotations or {})
                          .get(NETWORKS_ANNOTATION, "[]"))
        kept = sorted({n["interface"] for n in used} - links)
        if kept:
            cycle.log("OBSERVE", f"{dev['name']} (skipped): its pod still uses "
                                 f"{', '.join(kept)} -> these links are kept")
            links |= set(kept)
    links = sorted(links)

    # ---- Links (Multus NetworkAttachmentDefinitions)
    try:
        existing = custom.list_namespaced_custom_object(
            NAD_GROUP, NAD_VERSION, namespace, NAD_PLURAL, label_selector=f"network={name}")
    except ApiException as e:
        if e.status != 404:
            raise
        cycle.log("OBSERVE", "NetworkAttachmentDefinition is not a known resource type",
                  logging.ERROR)
        cycle.log("DIFF", "links cannot be created: is Multus installed?", logging.ERROR)
        return "Error", f"0/{len(devices)}", "Unknown", {
            "links": "NetworkAttachmentDefinition not found: is Multus installed?"}
    found = {item["metadata"]["labels"].get("link"): item["metadata"]["name"]
             for item in existing["items"]}
    cycle.log("OBSERVE", f"links found: {', '.join(sorted(found)) or 'none'}")
    for link in links:
        if link not in found:
            cycle.log("DIFF", f"link {link}: missing")
            cycle.log("ACT", f"create NetworkAttachmentDefinition {name}-{link}")
            custom.create_namespaced_custom_object(NAD_GROUP, NAD_VERSION, namespace,
                                                   NAD_PLURAL, owned(link_network(name, link, namespace)))
    for link, nad_name in sorted(found.items()):
        if link not in links:
            cycle.log("DIFF", f"link {link}: no longer used by any device")
            cycle.log("ACT", f"delete NetworkAttachmentDefinition {nad_name}")
            custom.delete_namespaced_custom_object(NAD_GROUP, NAD_VERSION, namespace,
                                                   NAD_PLURAL, nad_name)

    ensure(cycle, "ConfigMap", f"{name}-yang-modules", core.read_namespaced_config_map,
           core.create_namespaced_config_map, namespace, owned(yang_configmap(name, namespace)))

    configured = 0
    checked = 0      # devices whose NETCONF configuration was read
    drifted = []     # devices whose NETCONF configuration had been changed
    for dev in valid:
        device = dev["name"]
        obj_name = f"{name}-{device}"
        interfaces = dev.get("interfaces", [])

        # ---- Kubernetes objects of the device
        ensure(cycle, "ConfigMap", f"{obj_name}-startup", core.read_namespaced_config_map,
               core.create_namespaced_config_map, namespace,
               owned(startup_configmap(name, device, namespace)))
        networks = networks_annotation(name, interfaces)
        wanted_dep = owned(deployment(name, device, namespace, networks))
        dep = ensure(cycle, "Deployment", obj_name, apps.read_namespaced_deployment,
                     apps.create_namespaced_deployment, namespace, wanted_dep)
        svc = ensure(cycle, "Service", obj_name, core.read_namespaced_service,
                     core.create_namespaced_service, namespace,
                     owned(service(name, device, namespace)))
        current = (dep.spec.template.metadata.annotations or {}).get(NETWORKS_ANNOTATION)
        if current != networks:
            # Multus sets the interfaces only when a pod starts.
            cycle.log("DIFF", f"{device}: the Deployment asks Multus for "
                              f"{fmt_networks(current)}, desired {fmt_networks(networks)}")
            cycle.log("ACT", f"{device}: replace Deployment {obj_name} -> the pod restarts, "
                             f"because Multus sets the interfaces only when a pod starts")
            apps.replace_namespaced_deployment(obj_name, namespace, wanted_dep)
            report[device] = "Starting"
            continue
        ready = (dep.status.ready_replicas or 0) if dep.status else 0
        if dep.status and dep.status.observed_generation != dep.metadata.generation:
            ready = 0  # just changed: the numbers are still those of the old pod
        cycle.log("OBSERVE", f"{device}: Deployment {ready}/{dep.spec.replicas} ready, "
                             f"Service {svc.spec.cluster_ip}")
        if not ready:
            cycle.log("DIFF", f"{device}: pod not ready -> NETCONF in a next cycle")
            report[device] = "Starting"
            continue

        # ---- NETCONF configuration of the device, through its Service
        wanted = desired_addresses(interfaces)
        try:
            with netconf_session(svc.spec.cluster_ip) as conn:
                current = read_addresses(conn)
                checked += 1
                cycle.log("OBSERVE", f"{device}: NETCONF get-config: " + ", ".join(
                    f"{itf}={fmt(current.get(itf, set()))}" for itf in sorted(wanted)))
                changes = {itf: addr for itf, addr in wanted.items()
                           if current.get(itf) != {addr}}
                if not changes:
                    cycle.log("DIFF", f"{device}: no difference")
                    report[device] = "Configured"
                else:
                    # A device that has just started has no address at all: it is
                    # waiting for its first configuration, nobody changed it.
                    new = not any(current.get(itf) for itf in wanted)
                    for itf, (ip, prefix) in changes.items():
                        now = current.get(itf, set())
                        state = f"is {fmt(now)}" if now else "has no IP"
                        cycle.log("DIFF", f"{device}: {itf} {state}, desired {ip}/{prefix}")
                    if new:
                        cycle.log("DIFF", f"{device}: new device, not configured yet (no drift)")
                    else:
                        drifted.append(device)
                        cycle.log("WARN", f"{device}: NETCONF DRIFT detected on "
                                          f"{', '.join(sorted(changes))}: the configuration was "
                                          f"changed on the device, not in the GNodeB",
                                  logging.WARNING)
                    conn.edit_config(target="running", config=config_xml(changes))
                    cycle.log("ACT", f"{device}: NETCONF edit-config " + ", ".join(
                        f"{itf}={ip}/{prefix}" for itf, (ip, prefix) in changes.items())
                        + ("" if new else " -> configuration sent again, the pod is not restarted"))
                    report[device] = (f"Configured ({len(changes)} sent)" if new else
                                      f"Configured (drift repaired: {', '.join(sorted(changes))})")
            configured += 1
        except Exception as e:  # device not reachable yet, ...
            report[device] = f"Error: {e}"[:200]
            cycle.log("OBSERVE", f"{device}: NETCONF error: {e} -> retry in a next cycle",
                      logging.WARNING)

    phase = "Ready" if configured == len(devices) else "Progressing"
    drift = "Yes" if drifted else "No" if checked == len(devices) else "Unknown"
    return phase, f"{configured}/{len(devices)}", drift, report
