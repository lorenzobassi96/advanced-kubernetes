"""Website operator.

For every `Website` custom resource it keeps in sync:
  - a ConfigMap with the HTML page
  - a Deployment running nginx (optionally with a logging sidecar)
  - a Service in front of the Deployment
  - (optional) a CronJob that rotates the access logs
"""
import hashlib
import html

import kopf
import kubernetes.client as k8s
from kubernetes.client.rest import ApiException

GROUP, VERSION, PLURAL = "unibo.it", "v1", "websites"

NGINX_IMAGE = "nginx:1.27-alpine"
SIDECAR_IMAGE = "busybox:1.37"
KUBECTL_IMAGE = "alpine/k8s:1.31.2"
LOG_DIR = "/var/log/nginx"
LOG_FILE = f"{LOG_DIR}/access.log"

PAGE = """<!DOCTYPE html>
<html>
  <head><meta charset="utf-8"><title>{title}</title></head>
  <body style="background:{color};font-family:sans-serif;text-align:center;padding-top:15%">
    <h1>{title}</h1>
    <p>{message}</p>
  </body>
</html>
"""


# ---------------------------------------------------------------- helpers
def labels_for(name):
    # These labels are what Services, Deployments and Jobs use to find the Pods.
    return {"app": "website", "website": name}


def _meta(name, namespace, extra_labels=None):
    labels = labels_for(name)
    labels.update(extra_labels or {})
    return {"name": name, "namespace": namespace, "labels": labels}


def _create_or_replace(read, create, replace, name, namespace, body):
    try:
        read(name, namespace)
    except ApiException as e:
        if e.status != 404:
            raise
        create(namespace, body)
    else:
        replace(name, namespace, body)


def _delete_if_exists(delete, name, namespace):
    try:
        delete(name, namespace)
    except ApiException as e:
        if e.status != 404:
            raise


# ------------------------------------------------------------- manifests
def configmap(name, namespace, spec):
    content = PAGE.format(
        title=html.escape(spec.get("title", "Hello!")),
        message=html.escape(spec.get("message", "Welcome to my website")),
        color=html.escape(spec.get("color", "white")),
    )
    return {
        "metadata": _meta(f"{name}-html", namespace),
        "data": {"index.html": content},
    }


def deployment(name, namespace, spec, content_hash):
    logging_on = (spec.get("logging") or {}).get("enabled", False)

    nginx = {
        "name": "nginx",
        "image": NGINX_IMAGE,
        "ports": [{"containerPort": 80}],
        "volumeMounts": [
            {"name": "html", "mountPath": "/usr/share/nginx/html"},
        ],
    }
    volumes = [{"name": "html", "configMap": {"name": f"{name}-html"}}]
    containers = [nginx]

    if logging_on:
        # Mounting an emptyDir over /var/log/nginx hides the default
        # /dev/stdout symlinks, so nginx writes real log files.
        nginx["volumeMounts"].append({"name": "logs", "mountPath": LOG_DIR})
        volumes.append({"name": "logs", "emptyDir": {}})
        containers.append({
            "name": "log-sidecar",
            "image": SIDECAR_IMAGE,
            # -F: keep following even if the file is truncated or re-created
            "command": ["sh", "-c", f"touch {LOG_FILE}; tail -F {LOG_FILE}"],
            "volumeMounts": [{"name": "logs", "mountPath": LOG_DIR}],
        })

    return {
        "metadata": _meta(name, namespace),
        "spec": {
            "replicas": spec.get("replicas", 1),
            "selector": {"matchLabels": labels_for(name)},
            "template": {
                "metadata": {
                    "labels": labels_for(name),
                    # A change of the page changes the hash -> Pods are restarted
                    "annotations": {"unibo.it/content-hash": content_hash},
                },
                "spec": {"containers": containers, "volumes": volumes},
            },
        },
    }


def service(name, namespace):
    return {
        "metadata": _meta(name, namespace),
        "spec": {
            "selector": labels_for(name),
            "ports": [{"port": 80, "targetPort": 80}],
        },
    }


def rotator_rbac(name, namespace):
    sa = {"metadata": _meta(f"{name}-log-rotator", namespace)}
    role = {
        "metadata": _meta(f"{name}-log-rotator", namespace),
        "rules": [
            {"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list"]},
            {"apiGroups": [""], "resources": ["pods/exec"], "verbs": ["create"]},
        ],
    }
    binding = {
        "metadata": _meta(f"{name}-log-rotator", namespace),
        "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "Role",
                    "name": f"{name}-log-rotator"},
        "subjects": [{"kind": "ServiceAccount", "name": f"{name}-log-rotator",
                      "namespace": namespace}],
    }
    return sa, role, binding


def rotator_cronjob(name, namespace, schedule):
    script = (
        f"for pod in $(kubectl get pods -l app=website,website={name} -o name); do "
        f"echo \"Rotating logs on $pod...\"; "
        f"kubectl exec $pod -c nginx -- sh -c ': > {LOG_FILE}'; "
        f"done"
    )
    pod_labels = {"app": "website-log-rotator", "website": name}
    return {
        "metadata": _meta(f"{name}-log-rotator", namespace),
        "spec": {
            "schedule": schedule,
            "concurrencyPolicy": "Forbid",
            "jobTemplate": {"spec": {"template": {
                "metadata": {"labels": pod_labels},
                "spec": {
                    "serviceAccountName": f"{name}-log-rotator",
                    "restartPolicy": "Never",
                    "containers": [{
                        "name": "rotator",
                        "image": KUBECTL_IMAGE,
                        "command": ["sh", "-c", script],
                    }],
                },
            }}},
        },
    }


# ------------------------------------------------------------- reconcile
@kopf.on.create(GROUP, VERSION, PLURAL)
@kopf.on.update(GROUP, VERSION, PLURAL)
@kopf.on.resume(GROUP, VERSION, PLURAL)
@kopf.timer(GROUP, VERSION, PLURAL, interval=20, initial_delay=20)
def reconcile(spec, name, namespace, body, patch, logger, **_):
    core = k8s.CoreV1Api()
    apps = k8s.AppsV1Api()
    batch = k8s.BatchV1Api()
    rbac = k8s.RbacAuthorizationV1Api()

    def owned(manifest):
        # ownerReferences: when the Website is deleted, Kubernetes garbage
        # collects everything that belongs to it.
        kopf.adopt(manifest, owner=body)
        return manifest

    # 1. ConfigMap with the page
    cm = owned(configmap(name, namespace, spec))
    content_hash = hashlib.sha256(cm["data"]["index.html"].encode()).hexdigest()[:16]
    _create_or_replace(core.read_namespaced_config_map, core.create_namespaced_config_map,
                       core.replace_namespaced_config_map,
                       cm["metadata"]["name"], namespace, cm)

    # 2. Deployment
    dep = owned(deployment(name, namespace, spec, content_hash))
    _create_or_replace(apps.read_namespaced_deployment, apps.create_namespaced_deployment,
                       apps.replace_namespaced_deployment, name, namespace, dep)

    # 3. Service
    svc = owned(service(name, namespace))
    try:
        core.read_namespaced_service(name, namespace)
    except ApiException as e:
        if e.status != 404:
            raise
        core.create_namespaced_service(namespace, svc)

    # 4. Optional log rotation CronJob (+ the RBAC it needs)
    logging_spec = spec.get("logging") or {}
    rotate_every = logging_spec.get("rotateEvery")
    rot_name = f"{name}-log-rotator"
    if logging_spec.get("enabled", False) and rotate_every:
        sa, role, binding = (owned(m) for m in rotator_rbac(name, namespace))
        _create_or_replace(core.read_namespaced_service_account,
                           core.create_namespaced_service_account,
                           core.replace_namespaced_service_account, rot_name, namespace, sa)
        _create_or_replace(rbac.read_namespaced_role, rbac.create_namespaced_role,
                           rbac.replace_namespaced_role, rot_name, namespace, role)
        _create_or_replace(rbac.read_namespaced_role_binding,
                           rbac.create_namespaced_role_binding,
                           rbac.replace_namespaced_role_binding, rot_name, namespace, binding)
        cj = owned(rotator_cronjob(name, namespace, rotate_every))
        _create_or_replace(batch.read_namespaced_cron_job, batch.create_namespaced_cron_job,
                           batch.replace_namespaced_cron_job, rot_name, namespace, cj)
    else:
        _delete_if_exists(batch.delete_namespaced_cron_job, rot_name, namespace)
        _delete_if_exists(rbac.delete_namespaced_role_binding, rot_name, namespace)
        _delete_if_exists(rbac.delete_namespaced_role, rot_name, namespace)
        _delete_if_exists(core.delete_namespaced_service_account, rot_name, namespace)

    # 5. Status, visible with `kubectl get websites`
    current = apps.read_namespaced_deployment_status(name, namespace)
    ready = current.status.ready_replicas or 0
    wanted = spec.get("replicas", 1)
    patch.status["ready"] = f"{ready}/{wanted}"
    patch.status["phase"] = "Ready" if ready == wanted else "Progressing"
    logger.info(f"Website {name} reconciled ({ready}/{wanted} replicas ready)")
