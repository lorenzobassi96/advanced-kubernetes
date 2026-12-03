"""NETCONF operator.

For every `GNodeB` custom resource it:
  - deploys one simulated O-RAN NETCONF device (O-DU, O-CU-CP, O-CU-UP)
    per entry of spec.devices
    (ConfigMaps with YANG modules and startup config, Deployment, Service)
  - connects to each device with NETCONF and configures the IPv4 address of
    its interfaces as described in the resource
  - every 20 seconds reads the configuration back and fixes any difference
    (device restarted, address changed by hand, resource edited)
  - does nothing while spec.paused is true
"""
import ipaddress
import logging
import pathlib

import kopf
import kubernetes.client as k8s
from kubernetes.client.rest import ApiException
from lxml import etree
from ncclient import manager

GROUP, VERSION, PLURAL = "unibo.it", "v1", "gnodebs"

DEVICE_IMAGE = "ghcr.io/notconf/notconf:14265929521"
INIT_IMAGE = "busybox:1.37"
NETCONF_PORT = 830
NETCONF_USER = NETCONF_PASSWORD = "admin"

FILES = pathlib.Path(__file__).parent / "files"
NS_IF = "urn:ietf:params:xml:ns:yang:ietf-interfaces"
NS_IP = "urn:ietf:params:xml:ns:yang:ietf-ip"
NS_NC = "urn:ietf:params:xml:ns:netconf:base:1.0"


# ---------------------------------------------------------------- helpers
def labels_for(network, device):
    return {"app": "netconf-device", "network": network, "device": device}


def _create_or_replace(read, create, replace, name, namespace, body):
    try:
        read(name, namespace)
    except ApiException as e:
        if e.status != 404:
            raise
        create(namespace, body)
    else:
        replace(name, namespace, body)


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


def deployment(network, device, namespace):
    name = f"{network}-{device}"
    labels = labels_for(network, device)
    prepare = ("for f in /src/yang/*; do cp \"$f\" \"/yang-modules/$(basename \"$f\" "
               "| sed 's/__at__/@/')\"; done; "
               "mkdir -p /yang-modules/startup && cp /src/startup/* /yang-modules/startup/")
    return {
        "metadata": {"name": name, "namespace": namespace, "labels": labels},
        "spec": {
            "replicas": 1,
            "selector": {"matchLabels": labels},
            "template": {
                "metadata": {"labels": labels},
                "spec": {
                    "terminationGracePeriodSeconds": 5,
                    "initContainers": [{
                        "name": "prepare-yang",
                        "image": INIT_IMAGE,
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
    """[{name: f1-c, ipv4: 10.0.1.1/30}] -> {"f1-c": ("10.0.1.1", 30)}"""
    result = {}
    for itf in interfaces:
        addr = ipaddress.ip_interface(itf["ipv4"])
        result[itf["name"]] = (str(addr.ip), addr.network.prefixlen)
    return result


def read_addresses(conn):
    """Return {"f1-c": {("10.0.1.1", 30)}, ...} from the running datastore."""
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


def configure_device(host, wanted, logger, device):
    """Apply the wanted addresses if they differ. Returns the number of changes."""
    with manager.connect(host=host, port=NETCONF_PORT, username=NETCONF_USER,
                         password=NETCONF_PASSWORD, hostkey_verify=False,
                         look_for_keys=False, allow_agent=False, timeout=10) as conn:
        current = read_addresses(conn)
        missing = sorted(set(wanted) - set(current))
        if missing:
            raise ValueError(f"interface {', '.join(missing)} does not exist on this device "
                             f"(available: {', '.join(sorted(current))})")
        changes = {name: addr for name, addr in wanted.items()
                   if current.get(name) != {addr}}
        if changes:
            conn.edit_config(target="running", config=config_xml(changes))
            for name, (ip, prefix) in changes.items():
                logger.info(f"{device}: {name} set to {ip}/{prefix} via NETCONF")
        return len(changes)


# ------------------------------------------------------------- reconcile
@kopf.on.startup()
def quiet_logs(**_):
    # ncclient and paramiko print every NETCONF message: keep the logs readable.
    for name in ("ncclient", "paramiko"):
        logging.getLogger(name).setLevel(logging.WARNING)


@kopf.on.create(GROUP, VERSION, PLURAL)
@kopf.on.update(GROUP, VERSION, PLURAL)
@kopf.on.resume(GROUP, VERSION, PLURAL)
@kopf.timer(GROUP, VERSION, PLURAL, interval=20, initial_delay=20)
def reconcile(spec, name, namespace, body, patch, logger, **_):
    # Maintenance mode: leave the devices as they are until it is turned off.
    if spec.get("paused", False):
        patch.status["phase"] = "Paused"
        logger.info(f"{name} is paused: nothing is checked or changed")
        return

    core = k8s.CoreV1Api()
    apps = k8s.AppsV1Api()

    def owned(manifest):
        # When the GNodeB is deleted, everything it owns is deleted too.
        kopf.adopt(manifest, owner=body)
        return manifest

    yang = owned(yang_configmap(name, namespace))
    _create_or_replace(core.read_namespaced_config_map, core.create_namespaced_config_map,
                       core.replace_namespaced_config_map,
                       yang["metadata"]["name"], namespace, yang)

    devices = spec.get("devices", [])
    report = {}
    configured = 0
    for dev in devices:
        device = dev["name"]
        obj_name = f"{name}-{device}"

        # 1. Deploy the device (only if missing: no need to restart it)
        cm = owned(startup_configmap(name, device, namespace))
        _create_or_replace(core.read_namespaced_config_map,
                           core.create_namespaced_config_map,
                           core.replace_namespaced_config_map,
                           cm["metadata"]["name"], namespace, cm)
        try:
            dep = apps.read_namespaced_deployment(obj_name, namespace)
        except ApiException as e:
            if e.status != 404:
                raise
            apps.create_namespaced_deployment(namespace, owned(deployment(name, device, namespace)))
            dep = None
        try:
            svc = core.read_namespaced_service(obj_name, namespace)
        except ApiException as e:
            if e.status != 404:
                raise
            svc = core.create_namespaced_service(namespace, owned(service(name, device, namespace)))

        # 2. Configure it via NETCONF, through its Service (stable address)
        if dep is None or not (dep.status.ready_replicas or 0):
            report[device] = "Starting"
            continue
        try:
            changes = configure_device(svc.spec.cluster_ip,
                                       desired_addresses(dev.get("interfaces", [])),
                                       logger, device)
            report[device] = "Configured" if not changes else f"Configured ({changes} fixed)"
            configured += 1
        except Exception as e:  # device not ready yet, wrong interface name, ...
            report[device] = f"Error: {e}"[:200]
            logger.warning(f"{device}: {e}")

    patch.status["devices"] = report
    patch.status["configured"] = f"{configured}/{len(devices)}"
    patch.status["phase"] = "Ready" if configured == len(devices) else "Progressing"
