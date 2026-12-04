# Advanced Kubernetes Class

## Table of Contents
1. [Course Overview](#course-overview)
2. [Prerequisites](#prerequisites)
3. [Quick Start](#quick-start-cloning-and-syncing-this-repository)
4. [Module 1: Istio](#module-1-service-mesh)
5. [Module 2: Network Automation with an Operator](#module-2-network-automation-with-an-operator-netconf)
6. [Class Activity: Break the Operator](#class-activity-break-the-operator)
7. [Assignment: A Second gNodeB and Maintenance Mode](#assignment-a-second-gnodeb-and-maintenance-mode)
8. [Resources](#resources)
9. [Contributing](#contributing)
10. [Appendix A: Kubernetes Distribution (k0s)](#appendix-a-environment-setup)

---

## Course Overview

This class is designed for users who want to deepen their understanding of Kubernetes and its ecosystem. The course combines theory with hands-on labs to ensure practical experience.

### Objectives
- Master advanced Kubernetes concepts and tools
- Integrate and operate Istio as a service mesh for traffic management, security and observability
- Work with operators to automate and extend cluster functionality

### Learning Outcomes
By the end of this course, you will be able to:
- Deploy and manage Istio for traffic management, security, and observability
- Deploy a Kubernetes operator, extend its CRD and use its custom resources to drive its reconciliation loop

### Course Structure
The course is divided into modules, each focusing on a key advanced concept:
1. Istio (service mesh)
2. Operators: network automation with an operator (NETCONF)

Each module includes:
- Conceptual overview
- Installation and configuration steps
- Hands-on labs and exercises

---

## Prerequisites

### Technical Prerequisites
- Basic understanding of Kubernetes concepts (pods, deployments, services)
- Experience with Linux command line operations
- Familiarity with YAML configuration files
- Basic networking knowledge (IP addresses, subnets, interfaces)

### Hardware & Software Requirements
- A computer with at least 2 CPU cores and 4GB RAM (8GB recommended)
- Internet access for downloading packages and images
- Ability to run virtual machines or containers (for labs)

### Supported Operating Systems
- Debian/Ubuntu
- SUSE/openSUSE
- Red Hat/CentOS/Fedora
- Windows 10/11 with WSL2 - ensure systemd is enabled on the WSL distro

---

## Quick Start: Cloning and Syncing This Repository

> NOTE: This course assumes you have a running Kubernetes distribution. If not, please refer to [Appendix A: Kubernetes Distribution (k0s)](#appendix-a-environment-setup).

To get started with the course materials:

1. **Clone the repository:**
   ```bash
   git clone --branch course/2026 https://github.com/lorenzobassi96/advanced-kubernetes.git
   cd advanced-kubernetes
   ```
2. **Keep your local copy up to date:**
   ```bash
   git pull
   ```
   Run this command regularly to fetch the latest updates and improvements.

---

## Module 1: Service Mesh

### Introduction to Istio
Istio is a popular open-source service mesh that provides advanced traffic management, security, and observability for microservices running in Kubernetes. It enables you to control, secure, and monitor service-to-service communication without modifying application code. Kiali is an observability console for Istio, offering service mesh visualization, traffic flow analysis, and configuration validation.

> **Why Istio?**  
> Istio is widely adopted in production environments for its rich feature set, strong community support, and seamless integration with Kubernetes. Compared to other service meshes (e.g., Linkerd, Consul), Istio offers advanced traffic control, security policies, and deep observability, making it ideal for telco and enterprise scenarios.

**Key Concepts:**
- **Service Mesh:** An infrastructure layer that transparently manages service-to-service communication, enabling features like traffic control, security, and observability.
- **Envoy Proxy:** A lightweight sidecar proxy deployed with each service, intercepting all inbound and outbound traffic to enable routing, security, and telemetry.
- **Control Plane (Istiod):** The component that manages configuration, policies, and service discovery for the mesh.
- **Data Plane:** The network of Envoy proxies that handle actual traffic between services, enforcing policies and collecting telemetry.

### Traffic Management, Security, and Observability
- **Traffic Management:** Enables advanced routing, load balancing, blue/green deployments, and canary releases for safer application updates.
- **Security:** Provides mutual TLS, authentication, and authorization between services, ensuring secure and compliant communication.
- **Observability:** Offers telemetry, tracing, and monitoring of service interactions, helping you visualize traffic flows and troubleshoot issues quickly.

#### Exercise 1: Install Istio and Verify

- Objective: Deploy Istio and confirm system components are running
- Steps:
  1. **Installation options:** Istio can be installed either via Helm chart or using *istioctl*, the official CLI tool. For simplicity and consistency in labs, we use *istioctl*, which automates many steps and is recommended for beginners. In production, Helm charts are often used for advanced customizations and CI/CD integration.

	  **Quick install (recommended for labs):**

	  ```bash
	  curl -L https://istio.io/downloadIstio | ISTIO_VERSION=1.28.0 sh - # Downloads and extracts the specified Istio version.
	  export PATH="$PWD/istio-1.28.0/bin:$PATH" # Adds Istio binaries to your PATH for easy access.
	  istioctl install --set profile=minimal -y # Installs Istio with the minimal profile, suitable for labs and quick demos.
	  ```

	  **Verify installation:**
	  ```bash
	  kubectl get pods -n istio-system # Checks that Istio components are running in the `istio-system` namespace.
	  ```

	  Refer to the [Istio documentation](https://istio.io/latest/docs/setup/) for advanced options and production-grade profiles.

	  **Troubleshooting tips:**
	  - If pods are not starting, check events with `kubectl describe pod <pod-name> -n istio-system`.
	  - Ensure your cluster has enough resources (CPU, RAM).
	  - If `istioctl` is not found, verify your PATH and installation steps.

  2. **Install observability tools:** Kiali is an observability console for Istio, providing service graph, traffic flow, and configuration validation. By default, Kiali requires additional telemetry tools such as Prometheus and Grafana to display data in its UI.

	  **Quick install (recommended for labs):**
	  - The following commands deploy Kiali, Prometheus, and Grafana in your cluster:
	  ```bash
	  kubectl apply -f https://raw.githubusercontent.com/istio/istio/release-1.28/samples/addons/kiali.yaml
	  kubectl apply -f https://raw.githubusercontent.com/istio/istio/release-1.28/samples/addons/prometheus.yaml
	  kubectl apply -f https://raw.githubusercontent.com/istio/istio/release-1.28/samples/addons/grafana.yaml
	  ```
	  **Verify installation:**
	  ```bash
	  kubectl get pods -n istio-system -w # Watches the status of pods in the `istio-system` namespace until they are running.
	  ```

	  **Troubleshooting tips:**
	  - If pods are stuck in `Pending` or `CrashLoopBackOff`, check logs with `kubectl logs <pod-name> -n istio-system`.
	  - Network or resource issues may delay startup; ensure your environment meets requirements.

  3. **Access Kiali dashboard:**
	  We will temporarily forward the Kiali service to your local machine. Ideally, this could be handled differently (e.g. Ingress, NodePort, etc.), but given the scope of the exercise and the nature of the tool (debug, not production) this is the easiest approach.
	  
	  ```bash
	  kubectl port-forward -n istio-system svc/kiali 20001:20001 &
	  ```
	  The dashboard will be accessible at [http://localhost:20001](http://localhost:20001) while the terminal session is active.
	  > **Note:** The port-forward session must remain open to access Kiali. Close the terminal or interrupt the command to stop access. If you plan to run other commands while the UI stays open, you can consider either to open another terminal shell or append *" &"* by the end of the previous command (in this case, remember to close it when done with *"fg"* command and CTRL+C).

	  You can navigate through the UI, but at this point you will not see much until sample applications are deployed and traffic is generated.

#### Exercise 2: Deploy Sample Application
This is a revised example out of https://istio.io/latest/docs/setup/install/multicluster/verify/


- Objective: Deploy a sample app with Istio sidecars injected
- Steps:
  1. **Namespace labeling and sidecar injection:**
	  - Istio uses automatic sidecar injection to add an Envoy proxy container to each pod in a labeled namespace. This enables traffic management, security, and observability features for all services in that namespace.
	  - The label `istio-injection=enabled` triggers this behavior.
	  ```bash
	  kubectl create namespace demo
	  kubectl label namespace demo istio-injection=enabled
	  ```

  2. **Deploy the sample app:**
	  - The sample app (`helloworld.yaml`) is a simple HTTP service used for demonstration and testing Istio features. Deploy it to the labeled namespace:
	  ```bash
	  kubectl apply -n demo -f https://raw.githubusercontent.com/istio/istio/release-1.28/samples/helloworld/helloworld.yaml
	  kubectl get pods -n demo -w 
	  ```

  3. **Verify sidecar injection:**
	- Each pod should have two containers: the application and the `istio-proxy` (Envoy sidecar). 
	- The Istio sidecar (Envoy) has been injected automatically! It was not part of the initial application deployed above -> it is possible to see there is no mention of istio-proxy in https://raw.githubusercontent.com/istio/istio/release-1.28/samples/helloworld/helloworld.yaml
	- To reliably check that all pods in the demo namespace now include the injected Istio sidecars, use the following syntax. There are better ways of doing this, especially with JSONpath. 
	```bash
	kubectl describe pod -n demo | grep -E "container.*istio-proxy"
	```

	- In the Kiali UI, the application will appear under the "Applications" tab once pods are running.

  4. **Generate traffic for observability:**
	  - Open the Traffic Graph in Kiali and select the *demo* namespace
	  - The Traffic Graph in Kiali will not show much until traffic is generated. Use the provided script to simulate requests:
	  ```bash
	  istio/helloworld-traffic.sh
	  ```
	  - Kiali UI will now show the ongoing traffic and service interactions.

  **Troubleshooting tips:**
  - If pods are stuck or not starting, check logs with `kubectl logs <pod-name> -n demo` and describe events with `kubectl describe pod <pod-name> -n demo`.
  - If Kiali UI does not show the app, verify that traffic is being generated and pods are healthy.

#### Exercise 3: Security


- Objective: Make mutual TLS (mTLS) **mandatory** in the `demo` namespace and see its effect on a client outside the mesh
- Background:
	- Mutual TLS (mTLS) encrypts traffic between services and lets each side verify the identity of the other.
	- Istio enables **auto mTLS** by default: two pods that both have the Envoy sidecar already talk to each other in mTLS, even if you did not configure anything.
	- By default the namespace is in **PERMISSIVE** mode: the sidecars accept both mTLS and plain-text traffic. Plain-text traffic comes from clients that are not part of the mesh (no sidecar).
	- A `PeerAuthentication` policy with mode **STRICT** makes mTLS mandatory: plain-text traffic is rejected.
- Steps:
  1. **Create a client outside the mesh:**
	  - The `legacy` namespace is **not** labeled for injection, so its pod has no sidecar and can only talk in plain text.
	  ```bash
	  kubectl create namespace legacy
	  kubectl run curl-legacy -n legacy --image=curlimages/curl --restart=Never --command -- sleep 86400
	  kubectl wait -n legacy --for=condition=Ready pod/curl-legacy
	  ```

  2. **Call the helloworld service in a loop (terminal 1):**
	  - Open a new terminal and leave this command running for the whole exercise. It calls the service once per second and prints the answer or the error.
	  ```bash
	  kubectl exec -n legacy curl-legacy -- sh -c 'while true; do curl -sS --max-time 2 helloworld.demo:5000/hello; sleep 1; done'
	  ```
	  - You should see answers like `Hello version: v1, instance: helloworld-v1-...`: in PERMISSIVE mode plain-text traffic is accepted.
	  - In the Kiali Traffic Graph select both the `demo` and `legacy` namespaces. The requests arrive at `helloworld` from a node called **`unknown`**, while `curl-legacy` appears alone, with no edges. Kiali builds the graph from the data reported by the sidecars: `curl-legacy` has no sidecar, so nobody reports *who* is sending these requests.

  3. **Apply the STRICT policy (terminal 2):**
	  ```bash
	  kubectl apply -f istio/mtls.yaml
	  kubectl get peerauthentication -n demo
	  ```
	  - Look at terminal 1: after a few seconds the answers are replaced by errors like `curl: (56) Recv failure: Connection reset by peer`. The sidecar of helloworld now rejects every request that is not mTLS.
	  - No restart is needed: Istio pushes the new policy to the sidecars on the fly.

  4. **Check that clients inside the mesh still work (terminal 2):**
	  - This script calls the same service from a pod of the `demo` namespace, which has a sidecar and therefore uses mTLS. Its requests are still answered.
	  ```bash
	  istio/helloworld-traffic.sh
	  ```
	  - Stop it with CTRL+C.

  5. **Bring the client into the mesh (terminal 2):**
	  - Label the `legacy` namespace for sidecar injection. The sidecar is added only when a pod is **created**, so the client pod must be recreated.
	  ```bash
	  kubectl label namespace legacy istio-injection=enabled
	  kubectl delete pod -n legacy curl-legacy
	  kubectl run curl-legacy -n legacy --image=curlimages/curl --restart=Never --command -- sleep 86400
	  kubectl wait -n legacy --for=condition=Ready pod/curl-legacy
	  kubectl get pod -n legacy curl-legacy   # READY 2/2: curl + istio-proxy
	  ```
	  - The loop in terminal 1 stopped when the old pod was deleted. Start it again (terminal 1):
	  ```bash
	  kubectl exec -n legacy curl-legacy -c curl-legacy -- sh -c 'while true; do curl -sS --max-time 2 helloworld.demo:5000/hello; sleep 1; done'
	  ```
	  - The answers are back, even though the STRICT policy is still applied: the client now has a sidecar, so its requests travel in mTLS.
	  - In Kiali the `unknown` node disappears after a minute and you now see an edge from **`curl-legacy`** to `helloworld`: the sidecar of the client reports its identity.

  6. **Remove the policy (terminal 2):**
	  ```bash
	  kubectl delete -f istio/mtls.yaml
	  ```
	  - The loop in terminal 1 keeps working: inside the mesh, auto mTLS is used anyway, with or without the STRICT policy.
	  - Stop the loop in terminal 1 with CTRL+C.

  **Troubleshooting tips:**
  - If the loop in terminal 1 fails even before applying the policy, check that the `demo` pods are running (`kubectl get pods -n demo`) and that, until step 5, the `legacy` namespace has **no** `istio-injection` label (`kubectl get ns legacy --show-labels`).
  - If in step 5 the pod shows `READY 1/1`, the sidecar was not injected: check the label on the `legacy` namespace and recreate the pod.
  - If the requests are not rejected after applying the policy, verify that it is present with `kubectl get peerauthentication -n demo` and wait a few seconds.
  - Check pod logs and events for errors related to mTLS or sidecar injection.

#### Exercise 4: Complex application traces
This is a simplified example taken from https://kiali.io/docs/tutorials/travels/


- Objective: Deploy a complex sample application composed of multiple microservices and visualize traces in Kiali
- Steps:
  1. **Install and label namespaces for sidecar injection:**
	  - The travel demo application consists of several microservices deployed across three namespaces. Label each namespace to enable automatic Envoy sidecar injection for observability and traffic management.
	  ```bash
	  kubectl create namespace travel-agency
	  kubectl create namespace travel-portal
	  kubectl create namespace travel-control

	  kubectl label namespace travel-agency istio-injection=enabled
	  kubectl label namespace travel-portal istio-injection=enabled
	  kubectl label namespace travel-control istio-injection=enabled
	  ```

  2. **Deploy the travel demo microservices:**
	  - Apply the manifests for each part of the application. These will create multiple interconnected services for a realistic microservices scenario.
	  ```bash
	  kubectl apply -f <(curl -L https://raw.githubusercontent.com/kiali/demos/master/travels/travel_agency.yaml) -n travel-agency
	  kubectl apply -f <(curl -L https://raw.githubusercontent.com/kiali/demos/master/travels/travel_portal.yaml) -n travel-portal
	  kubectl apply -f <(curl -L https://raw.githubusercontent.com/kiali/demos/master/travels/travel_control.yaml) -n travel-control
	  ```

  3. **Visualize traffic and traces in Kiali UI:**
	  - Once the pods are running and traffic is generated, open the Kiali dashboard and explore the Traffic Graph and Traces tabs. You should see multiple services interacting, with traces showing request flows across namespaces.
	  - Select all three `travel-*` namespaces in the *Namespace* menu with *Last 5m* and *Every 10s* refresh to see live traffic. The Traffic Graph should look similar to the following:

	  ![Kiali Traffic Graph for the travels demo](Kiali-graph-screen.png)

  4. **Inspect available data:**
	  - Inspect Traffic/Flags/Hosts/etc data for each HTTP and TCP connection.

  5. **Break a Service: edit its selector:**
	  - A Service sends traffic to the pods whose labels match its `spec.selector`. First look at the selector of the `hotels` Service and at the labels of the `hotels` pod:
	  ```bash
	  kubectl get svc hotels -n travel-agency -o jsonpath='{.spec.selector}{"\n"}'
	  kubectl get pods -n travel-agency -l app=hotels --show-labels
	  kubectl get endpointslices -n travel-agency -l kubernetes.io/service-name=hotels
	  ```
	  - Now edit the Service and change the selector from `app: hotels` to a label that no pod has, e.g. `app: hotelssss`:
	  ```bash
	  kubectl edit svc hotels -n travel-agency
	  ```
	  - Check again the EndpointSlice and the Service:
	  ```bash
	  kubectl get endpointslices -n travel-agency -l kubernetes.io/service-name=hotels
	  kubectl describe svc hotels -n travel-agency
	  kubectl get pods -n travel-agency -l app=hotels
	  ```
	  - The ENDPOINTS column of the EndpointSlice is now empty, while the `hotels` pod is still `Running`. Wait a couple of minutes and observe the Traffic Graph in Kiali (namespaces `travel-*`, *Last 1m*): look at the edge between `travels` and `hotels` and at the error percentages of the edges coming from `travel-portal`.
	  - **Questions:** is the Service gone? is the pod gone? what does Kiali show for `hotels`, and what is different from the case where the Service is **deleted** (`kubectl delete svc hotels -n travel-agency`)?
	  - Restore the original selector with `kubectl edit svc hotels -n travel-agency` (`app: hotels`) and check that the endpoint comes back and the traffic resumes.

  **Troubleshooting tips:**
  - If services do not appear in Kiali, check that all namespaces are labeled for injection and pods are healthy.
  - If traffic is not visible, ensure requests are being made between services (some demos include built-in traffic generators).
  - Use `kubectl get pods -n <namespace>` and `kubectl logs <pod-name> -n <namespace>` to diagnose issues.

---

### Istio Cleanup

To remove the sample applications and namespaces deployed for Istio labs, run:

```bash
# Remove helloworld demo and the client used in the mTLS exercise
kubectl delete namespace demo
kubectl delete namespace legacy

# Remove travel demo applications and namespaces
kubectl delete namespace travel-agency
kubectl delete namespace travel-portal
kubectl delete namespace travel-control
```

These commands may take a few minutes to complete, as Kubernetes will clean up all resources in the specified namespaces. You can safely press CTRL+C after a few seconds—the deletion request will continue in the background.

This cleanup step ensures your cluster is ready for the next exercises and prevents resource conflicts or leftover objects from previous labs.

Should you also want to cleanup Istio, follow these commands:
```bash
export PATH="$PWD/istio-1.28.0/bin:$PATH"
istioctl uninstall --purge
kubectl delete ns istio-system
```

---

### Istio Recap: Why Istio Is Important

Istio is a powerful service mesh for Kubernetes, providing advanced traffic management, security, and observability. It enables:
- Fine-grained control over service-to-service communication, allowing you to direct, split, and monitor traffic between microservices.
- Secure connections with mutual TLS (mTLS) and policy enforcement, protecting sensitive data and ensuring compliance.
- Deep visibility into microservice interactions and performance, making troubleshooting and optimization much easier.
- Resilient traffic routing, load balancing, and fault injection for robust, production-grade deployments.

**General Kubernetes Usefulness:**
Istio simplifies the management of complex microservice architectures, enforces security policies, and provides actionable insights into application behavior. Its integration with tools like Kiali, Prometheus, and Grafana makes it a cornerstone of modern Kubernetes operations.

**Telco/Enterprise Environment Example:**
In telecommunications and enterprise environments, Istio is especially valuable for:
- Managing network functions and O&M networks with strict security and traffic requirements
- Enabling service chaining, dynamic routing, and multi-tenant architectures
- Providing end-to-end encryption and authentication between network components
- Supporting policy-driven control for compliance and operational efficiency

*Istio empowers operators and developers to deliver secure, observable, and adaptable network services, making it a key technology for cloud-native NFV, SDN, and 5G deployments as well as large-scale enterprise applications.*

---

## Module 2: Network Automation with an Operator (NETCONF)

### Overview
In an O-RAN network, a base station (**gNodeB**) is split into components: the **O-DU** (Distributed Unit), the **O-CU-CP** (Central Unit, Control Plane) and the **O-CU-UP** (Central Unit, User Plane). They are connected by three networks:
- **Fronthaul (`fh`)**: O-DU ↔ **O-RU** (Radio Unit, the antenna side)
- **F1 midhaul (`f1-midhaul`)**: O-DU ↔ O-CU-CP and O-CU-UP, inside the gNodeB
- **Backhaul (`backhaul`)**: O-CU-CP and O-CU-UP ↔ **core network** (5GC)

Network components like these are configured through **NETCONF**, a protocol that reads and writes the configuration of a device as XML, following **YANG** models.

In this module you describe a whole gNodeB in a single custom resource (`GNodeB`), and an **operator** does the rest:
1. it **connects** the components: with **Multus** it adds to every pod one network interface per link (`fh`, `f1-midhaul`, `backhaul`), with the address of the IP plan
2. it **deploys** the three components
3. it **configures** them with NETCONF, and keeps them configured

Kubernetes knows how to run containers, but it does not know anything about NETCONF, O-RAN links or IP plans. The operator brings this knowledge into the cluster.

![The operator and the objects it creates](netconf-operator.png)

The O-RU and the core network are not part of the gNodeB: the Helm chart of the operator installs a simulated one of each (`ru-simulated` and `core-network`), only to have something to `ping`. They live in the same namespace as the gNodeB (`ran`), but they are **static**: the operator never creates, changes or configures them.

The IP plan used in this module:

| Component | Interface | IPv4 address | Link | Managed by |
|-----------|-----------|--------------|------|------------|
| `o-du` | `fh` | `10.0.0.1/24` | fronthaul, towards the O-RU | operator |
| `o-du` | `f1-midhaul` | `10.0.1.1/24` | F1 midhaul | operator |
| `o-cu-cp` | `f1-midhaul` | `10.0.1.2/24` | F1 midhaul | operator |
| `o-cu-cp` | `backhaul` | `10.0.2.1/24` | backhaul, towards the core network | operator |
| `o-cu-up` | `f1-midhaul` | `10.0.1.3/24` | F1 midhaul | operator |
| `o-cu-up` | `backhaul` | `10.0.2.2/24` | backhaul, towards the core network | operator |
| `ru-simulated` | `fh` | `10.0.0.100/24` | fronthaul | Helm (static) |
| `core-network` | `backhaul` | `10.0.2.100/24` | backhaul | Helm (static) |

![The interfaces of the gNodeB](netconf-interfaces.png)

> The components are simulated NETCONF devices (image `ghcr.io/notconf/notconf`): there is no real radio. The interfaces created by Multus are real, so the components can `ping` each other, but the device does not read them: its addresses are stored as NETCONF configuration. The operator keeps both aligned with the `GNodeB`.

### What is an operator?
Kubernetes already knows resources such as Pods, Deployments and Services. An operator teaches it something new. It has two parts:

- A **CRD** (Custom Resource Definition) extends the Kubernetes API with a new resource type, here `GNodeB`. It describes which fields the resource has (its *schema*). The CRD alone does nothing.
- A **controller**, the program that watches these resources and acts on them. Again and again it compares the *desired state* (the resource) with the *actual state* (the cluster and the devices) and fixes the differences: this is the **reconciliation loop**.

#### The reconciliation loop in the operator logs
The operator prints every step of the loop, so you can follow it with `kubectl logs`. Every line starts with the time, the `GNodeB` (`[namespace/name]`) and the number of the cycle (`#3`):

| Step | Meaning |
|------|---------|
| `WATCH` | The API server notifies the operator that a `GNodeB` was created, changed or deleted. The operator does not ask again and again: Kubernetes *pushes* the events to it. |
| `TRIGGER` | Why this cycle runs: an **event** (created, spec changed, operator restarted) or the **timer** (a periodic check every 20 seconds, because some changes, such as a NETCONF address changed by hand, do not produce any Kubernetes event). |
| `DESIRED` | The **desired state**: what the `spec` of the `GNodeB` asks for. |
| `OBSERVE` | The **actual state**: the Kubernetes objects that exist, and the configuration read from each device with NETCONF `get-config`. |
| `DIFF` | The **differences** between desired and actual state (`no difference` when everything is fine). |
| `ACT` | What the operator does to remove the differences: create an object, restart a pod, NETCONF `edit-config`. |
| `STATUS` | What the operator writes back in the `status` of the `GNodeB`, visible with `kubectl get gnb`. |
| `DELETE` | The `GNodeB` is being deleted: the operator removes its finalizer and Kubernetes deletes the objects it owns. |

A cycle where nothing is wrong ends with `no action(s)`: the loop keeps checking, but it acts only when something differs. This is the core idea of an operator: you declare *what* you want, and the loop observes, compares and acts until reality matches it.

The operator of this module is written in Python with **Kopf**, a framework that keeps the code short. Most production operators are written in Go, but the idea is the same. Read the code in [netconf/operator/app/netconf_operator.py](netconf/operator/app/netconf_operator.py).

### What is Multus?
Every pod normally has a single network interface, `eth0`, used for Services and DNS. **Multus** is a CNI plugin that adds **more interfaces** to a pod. Each extra network is described by a `NetworkAttachmentDefinition` (another CRD), and a pod asks for it with an annotation:
```yaml
metadata:
  annotations:
    k8s.v1.cni.cncf.io/networks: '[{"name": "bologna-fh", "interface": "fh", "ips": ["10.0.0.1/24"]}]'
```
In this module each link is a Linux bridge on the node: the pods attached to the same bridge can talk to each other.
- `f1-midhaul` is **private** to each gNodeB: the operator creates a new bridge for every `GNodeB`.
- `fh` and `backhaul` leave the gNodeB: they use two **shared** bridges, `ran-fh` and `ran-backhaul`, the same ones used by `ru-simulated` and `core-network`.

You will not write the `NetworkAttachmentDefinition`s of the gNodeB: the operator creates them from the `GNodeB`. The two of `ru-simulated` and `core-network` come with the Helm chart ([templates/ran-endpoints.yaml](netconf/operator/helm-netconf-operator/templates/ran-endpoints.yaml)).

### Lab Steps

#### 1. Install Multus

> **Prerequisite (WSL):** on WSL2 the root filesystem `/` is mounted as *private*, so the Multus init container fails with `path "/opt/cni/bin" is mounted on "/" but it is not a shared mount`. Make it shared before installing Multus:
> ```bash
> sudo mount --make-rshared /
> findmnt -o TARGET,PROPAGATION /   # must show: shared
> ```
> The setting is lost after `wsl --shutdown` or a reboot: run the command again before starting the lab.

```bash
curl -sL https://raw.githubusercontent.com/k8snetworkplumbingwg/multus-cni/v4.3.1/deployments/multus-daemonset.yml \
  | sed 's#multus-cni:snapshot#multus-cni:v4.3.1#' | kubectl apply -f -
kubectl rollout status daemonset/kube-multus-ds -n kube-system
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
```
Multus runs on every node (DaemonSet) and adds itself in front of the network plugin of the cluster: `eth0` keeps working as before.

Multus uses the standard CNI plugins `bridge` and `static`, which k0s already installs in `/opt/cni/bin`:
```bash
ls /opt/cni/bin | grep -xE 'bridge|static'
```

> **WSL:** the WSL2 kernel supports Linux bridges. If the pods do not get their interfaces, check that the module is available with `sudo modprobe bridge`.

#### 2. Install the operator with Helm
**Helm** is the package manager of Kubernetes: a *chart* bundles all the manifests of an application, so that they can be installed with one command. This chart contains the CRD, the RBAC, the operator Deployment, and the two static endpoints `ru-simulated` and `core-network`. If Helm is not installed yet:
```bash
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-4 | VERIFY_CHECKSUM=false bash
helm version
```
The chart uses two namespaces: `netconf-operator` for the operator, and `ran` for the RAN (the gNodeBs, `core-network` and `ru-simulated`). Create `ran` first, then install the operator:
```bash
kubectl create namespace ran
helm install netconf-operator netconf/operator/helm-netconf-operator --set image.tag=2026 -n netconf-operator --create-namespace
kubectl get pods -n netconf-operator
kubectl get pods,network-attachment-definitions -n ran
kubectl get crd gnodebs.unibo.it
```
This also applies the CRD found in `netconf/operator/helm-netconf-operator/crds/`. Wait until the three pods (`netconf-operator` in `netconf-operator`, `core-network` and `ru-simulated` in `ran`) are `Running`.

> **Why `--set image.tag=2026`?** The default values of the chart use the image tag `latest`. For this class use the tag `2026`. Any value of `values.yaml` can be overridden this way, without editing the file.

`core-network` and `ru-simulated` already have their Multus interface: look at it.
```bash
kubectl exec -n ran deploy/core-network -- ip -4 -br addr     # backhaul 10.0.2.100/24
kubectl exec -n ran deploy/ru-simulated -- ip -4 -br addr     # fh 10.0.0.100/24
```

#### 3. Start a NETCONF client in another namespace
To look at the components from outside, start a client in its own namespace, `neutralhost`, as the management system of a different organisation would. Its image (`lorenzobassi/netconf-client`, built from [netconf/client/Dockerfile](netconf/client/Dockerfile)) contains `netconf-console2` and `network-check`:
```bash
kubectl create namespace neutralhost
kubectl apply -f netconf/netconf-client.yaml
kubectl wait --for=condition=Ready pod/netconf-client -n neutralhost --timeout=180s
```
The components will live in another namespace (`ran`), so the client reaches them with the **FQDN** (Fully Qualified Domain Name) of their Service:
```
<service>.<namespace>.svc.cluster.local
```
A short name such as `bologna-o-du` is only searched in the namespace of the pod that asks for it (look at the `search` line of `kubectl exec -n neutralhost netconf-client -- cat /etc/resolv.conf`).

#### 4. Describe the gNodeB in a single resource
Open [netconf/examples/gnodeb-bologna.yaml](netconf/examples/gnodeb-bologna.yaml): it is the IP plan written as a `GNodeB` named `bologna`. Apply it and watch the operator work:
```bash
kubectl apply -f netconf/examples/gnodeb-bologna.yaml
kubectl get gnodebs -n ran -w      # Ctrl+C when CONFIGURED is 3/3
```
(`gnb` is a shortcut for `gnodebs`.) Look at what the operator created and at what it did:
```bash
kubectl get network-attachment-definitions,deployment,service,configmap,pods -n ran
kubectl get gnb bologna -n ran -o jsonpath='{.status.devices}'; echo
kubectl logs -n netconf-operator deploy/netconf-operator
```
In the logs, find the `WATCH` event `ADDED` and the first cycle (`TRIGGER event: GNodeB created`): all the `OBSERVE ... missing` lines are followed by an `ACT create ...` line. The operator:
1. created one `NetworkAttachmentDefinition` per link (`bologna-fh`, `bologna-f1-midhaul`, `bologna-backhaul`)
2. deployed the three components (`bologna-o-du`, `bologna-o-cu-cp`, `bologna-o-cu-up`), each with the Multus annotation for its interfaces
3. connected to each component with NETCONF through its Service, and sent the addresses. The pods were not ready during the first cycle (`pod not ready -> NETCONF in a next cycle`), so this happened in a later cycle, started by the timer: look for `NETCONF edit-config`

It did **not** touch `core-network` and `ru-simulated`: they are in the same namespace, but not in the `GNodeB`.

Look at the annotation of the O-DU pod, the one Multus reads:
```bash
kubectl get pod -n ran -l network=bologna,device=o-du -o jsonpath='{.items[0].metadata.annotations.k8s\.v1\.cni\.cncf\.io/networks}'; echo
```

Now read the NETCONF configuration of the O-DU from the client, and check the whole gNodeB with `network-check`:
```bash
kubectl exec -n neutralhost netconf-client -- netconf-console2 --port 830 --user admin --password admin --db running --host bologna-o-du.ran.svc.cluster.local --get-config
kubectl exec -n neutralhost netconf-client -- network-check --namespace ran --prefix bologna-
```
`network-check` reads the configuration of the three components through NETCONF and checks that both ends of every link are in the same network. The fronthaul has only one NETCONF end (the O-RU is not a NETCONF device), so only its address is checked. For each link it prints `OK`, `WARN` (for example an interface without IP) or `ERROR` (for example two ends in different networks). Add `--interval 10` to repeat the check every 10 seconds (Ctrl+C to stop). (`command terminated with exit code 1` only means that it found a link that is not `OK`.)

#### 5. Enter the components and ping
The image of the components contains only the NETCONF server: no shell, no `ip`, no `ping`. To enter a component, attach a **debug container** to its pod with `kubectl debug`. It uses the image `nicolaka/netshoot` (full of network tools) and shares the network of the pod, so it sees the same interfaces. The pod name changes every time the pod is recreated, so select it by **label** (`-l`):
```bash
kubectl debug -n ran -it $(kubectl get pod -n ran -l network=bologna,device=o-du -o name) \
  --image=nicolaka/netshoot:v0.17 --target=netconf -- bash
```
- `$(kubectl get pod ... -l network=bologna,device=o-du -o name)` prints the name of the pod with these labels (`pod/bologna-o-du-...`). For the other components use `device=o-cu-cp` or `device=o-cu-up`.
- `--target=netconf` is the container of the pod to attach to.

Inside the O-DU:
```bash
ip -4 -br addr            # eth0, fh, f1-midhaul
ping -c 2 10.0.0.100      # fronthaul: ru-simulated
ping -c 2 10.0.1.2        # F1 midhaul: O-CU-CP
ping -c 2 10.0.1.3        # F1 midhaul: O-CU-UP
ping -c 2 10.0.2.100      # backhaul: core-network
exit
```
Why does the last one fail? Look at the IP plan and the figure.

Now enter the O-CU-CP:
```bash
kubectl debug -n ran -it $(kubectl get pod -n ran -l network=bologna,device=o-cu-cp -o name) \
  --image=nicolaka/netshoot:v0.17 --target=netconf -- bash
```
Inside the O-CU-CP:
```bash
ip -4 -br addr            # eth0, f1-midhaul, backhaul
ping -c 2 10.0.1.1        # F1 midhaul: O-DU
ping -c 2 10.0.1.3        # F1 midhaul: O-CU-UP
ping -c 2 10.0.2.2        # backhaul: O-CU-UP
ping -c 2 10.0.2.100      # backhaul: core-network
ping -c 2 10.0.0.100      # fronthaul: ru-simulated
exit
```

And the O-CU-UP:
```bash
kubectl debug -n ran -it $(kubectl get pod -n ran -l network=bologna,device=o-cu-up -o name) \
  --image=nicolaka/netshoot:v0.17 --target=netconf -- bash
```
Inside the O-CU-UP:
```bash
ip -4 -br addr            # eth0, f1-midhaul, backhaul
ping -c 2 10.0.1.1        # F1 midhaul: O-DU
ping -c 2 10.0.1.2        # F1 midhaul: O-CU-CP
ping -c 2 10.0.2.1        # backhaul: O-CU-CP
ping -c 2 10.0.2.100      # backhaul: core-network
ping -c 2 10.0.0.100      # fronthaul: ru-simulated
exit
```
Why can't the two central units reach `ru-simulated`?

`core-network` and `ru-simulated` run `netshoot` themselves, so you can enter them with `kubectl exec`. From the core network, ping the two central units on the backhaul:
```bash
kubectl exec -n ran -it deploy/core-network -- bash
ping -c 2 10.0.2.1        # O-CU-CP
ping -c 2 10.0.2.2        # O-CU-UP
ping -c 2 10.0.1.1        # O-DU: why does it fail?
exit
```

> Every `kubectl debug` adds a new *ephemeral container* to the pod: you can see them with `kubectl describe pod`. They stop when you `exit`, and disappear when the pod is recreated.

#### 6. Restart a component
In a second terminal, leave `network-check` running every 5 seconds:
```bash
kubectl exec -n neutralhost netconf-client -- network-check --namespace ran --prefix bologna- --interval 5
```
In a third terminal, follow the operator logs (Ctrl+C to stop):
```bash
kubectl logs -n netconf-operator deploy/netconf-operator -f
```
Then delete the pod of the O-DU:
```bash
kubectl delete pod -n ran -l network=bologna,device=o-du
```
Kubernetes recreates the pod, and Multus gives it the same interfaces. But a new device starts with an empty NETCONF configuration: when the new pod is ready, the O-DU links become `WARN` (no IP). Within about 20 seconds the operator notices it and configures it again: the links go back to `OK`. Stop `network-check` with Ctrl+C.

In the logs, find the cycle that repaired the O-DU. What was its `TRIGGER`? Why was there no `WATCH` event for the restart of the pod?

Repeat the deletion, and this time run `kubectl get gnb -n ran` while `network-check` shows `WARN`. What does the `GNodeB` say? Who writes the `CONFIGURED` and `PHASE` columns, and when?

#### 7. Change a component by hand
Send a wrong address to the O-DU, as somebody in the field could do by mistake. The file [netconf/assignment/wrong-ip.xml](netconf/assignment/wrong-ip.xml) sets `f1-midhaul` to `10.9.9.9`:
```bash
kubectl cp netconf/assignment/. neutralhost/netconf-client:/tmp/assignment
kubectl exec -n neutralhost netconf-client -- netconf-console2 --port 830 --user admin --password admin --db running --host bologna-o-du.ran.svc.cluster.local --edit-config /tmp/assignment/wrong-ip.xml
```
Run `network-check` a few times and look at the operator logs (find the `DIFF` and `ACT` lines of the O-DU). Who wins, and why? Right after the change, does `kubectl get gnb -n ran` show the problem? Did the `f1-midhaul` interface of the pod change? Enter the O-DU as in step 5 and check with `ip -4 -br addr`.

#### 8. Change the gNodeB
Change an address in `netconf/examples/gnodeb-bologna.yaml`: `fh` of the `o-du` becomes `10.0.0.11/24`. Apply it and watch the pods:
```bash
kubectl apply -f netconf/examples/gnodeb-bologna.yaml
kubectl get pods -n ran -w      # Ctrl+C when the new o-du pod is Running
kubectl exec -n ran deploy/ru-simulated -- ping -c 2 10.0.0.11
```
Multus sets the interfaces only when a pod starts, so the operator **restarts** the O-DU with the new address, then configures it again with NETCONF. In the logs, follow the whole story: `WATCH event MODIFIED`, a cycle with `TRIGGER event: GNodeB spec changed` and `ACT ... replace Deployment`, then a cycle started by the timer with `NETCONF edit-config`.

Then try two mistakes and read what happens:
- an interface that does not exist on that component (for example `backhaul` on the `o-du`): look at `kubectl get gnb -n ran` and at `.status.devices`. Is the pod restarted?
- an address without prefix length (for example `10.0.0.1`): who rejects it, the operator or Kubernetes?

Restore the original file and apply it again.

#### 9. Clean up
```bash
kubectl delete gnb bologna -n ran
kubectl get all,network-attachment-definitions -n ran      # only core-network and ru-simulated are left
helm uninstall netconf-operator -n netconf-operator        # also removes core-network and ru-simulated
kubectl delete crd gnodebs.unibo.it
kubectl delete namespace ran neutralhost
```
Keep Multus installed if you continue with the activity and the assignment. To remove it:
```bash
curl -sL https://raw.githubusercontent.com/k8snetworkplumbingwg/multus-cni/v4.3.1/deployments/multus-daemonset.yml | kubectl delete -f -
sudo rm -rf /etc/cni/net.d/00-multus.conf /etc/cni/net.d/multus.d
```

### Questions for your report
- To get a working gNodeB, what did you write? What did the operator create? How would you deploy, connect and configure 10 gNodeBs by hand?
- What happens to the configuration when a component restarts? Why does Kubernetes alone not solve the problem?
- Why does changing an address restart the pod, while a wrong address sent by hand does not?
- Why does `bologna-o-du` not work as a name from `neutralhost`, while the FQDN does? Why do the client and the operator talk to the components through a Service, and not through the IP of the pod?
- Which errors are caught by the CRD schema, which by the operator, and which by the component?
- `eth0` and the Multus interfaces: what is each one used for?
- Why is `f1-midhaul` a private bridge of each gNodeB, while `fh` and `backhaul` are shared? Why does the operator not manage `core-network` and `ru-simulated`?
- In the operator logs, which cycles are started by an event and which by the timer? Which changes can be seen only by the timer, and why?

**Troubleshooting tips:**
- `helm install` fails with `no matches for kind "NetworkAttachmentDefinition"`: install Multus first (step 1), then uninstall and install the chart again.
- `helm install` fails with `namespaces "ran" not found`: create the namespace `ran` first (step 2), then uninstall and install the chart again.
- The `GNodeB` is in `Error` with `is Multus installed?`: install Multus (step 1).
- The pods have no `fh`, `f1-midhaul`... interfaces: Multus was installed after they started. Delete them (`kubectl delete pod -n ran -l network=bologna`), the new ones get the interfaces. If they still have none, read `kubectl describe pod` and the logs of Multus (`kubectl logs -n kube-system -l app=multus`).
- A ping from `core-network` or `ru-simulated` fails right after a component was recreated with the same address: they still remember the old MAC address (ARP cache, `ip neigh`). Wait about 10 seconds and ping again.
- `kubectl debug` stays at `If you don't see a command prompt, try pressing enter.`: press Enter. If it says that the pod is not found, check the labels with `kubectl get pods -n ran --show-labels`.
- `netconf-client` is not `Running`: check the events with `kubectl describe pod netconf-client -n neutralhost` (for example `ErrImagePull` if the image cannot be downloaded).
- `network-check` reports a name resolution error: check that the Service exists (`kubectl get svc -n ran`) and the `--prefix`.
- The `GNodeB` stays `Progressing`: read `.status.devices` and the `DIFF` lines in the operator logs (`kubectl logs -n netconf-operator deploy/netconf-operator`).

---

## Class Activity: Break the Operator

In this activity you do not write code: you break things on purpose, and find out what the operator of Module 2 repairs, what it does not repair, and why.

For each test:
1. **Before** running it, write in the table what you expect to happen (*Prediction*).
2. Run the commands and observe the result.
3. Write what really happened (*What happens*) and explain it (*Why*). A wrong prediction is not a mistake: explain what you had not considered.

### Your table

Copy this table into your report and fill it in:

| # | Test | Prediction | What happens | Why |
|---|------|------------|--------------|-----|
| 1 | Delete the operator pod, then change an IP address by hand | | | |
| 2 | Stop the operator (0 replicas), then change an IP address by hand | | | |
| 3 | Delete the Service of the O-DU | | | |
| 4 | Scale the Deployment of the O-CU-CP to 0 replicas | | | |
| 5 | Delete the Deployment of the O-CU-CP | | | |
| 6 | Apply a `GNodeB` with a valid change and an interface that does not exist | | | |
| 7 | Delete the `GNodeB` while the operator is stopped | | | |

### Preparation

You need the operator, the `GNodeB` `bologna` and the `netconf-client` pod of Module 2. If you already did the clean-up, repeat steps 1 to 4 of Module 2. All commands are run **on your machine**, from the root of the repository.

Copy the file with the wrong address into the client:
```bash
kubectl cp netconf/assignment/. neutralhost/netconf-client:/tmp/assignment
```

These commands are used in many tests.

**Show the state** of the `GNodeB`, and what the devices really have:
```bash
kubectl get gnb bologna -n ran
kubectl get gnb bologna -n ran -o jsonpath='{.status.devices}'; echo
kubectl exec -n neutralhost netconf-client -- network-check --namespace ran --prefix bologna-
```
(`command terminated with exit code 1` only means that `network-check` found a link that is not `OK`.)

**Change an IP address by hand** (`f1-midhaul` of the O-DU becomes `10.9.9.9`):
```bash
kubectl exec -n neutralhost netconf-client -- netconf-console2 --port 830 --user admin --password admin --db running --host bologna-o-du.ran.svc.cluster.local --edit-config /tmp/assignment/wrong-ip.xml
```
**Stop and start the operator:**
```bash
kubectl scale deployment netconf-operator -n netconf-operator --replicas=0    # stop
kubectl scale deployment netconf-operator -n netconf-operator --replicas=1    # start
```

Keep the operator logs open in a second terminal during the tests: `kubectl logs -n netconf-operator deploy/netconf-operator -f`. Use them in the *Why* column.

> Start every test from a healthy state: the `GNodeB` is `Ready` with `3/3`, and `network-check` shows only `OK`. After each action wait **at least one minute** before you write the result, and show the state more than once.

### The tests

#### Test 1: delete the operator pod
```bash
kubectl delete pod -n netconf-operator -l app=netconf-operator
kubectl get pods -n netconf-operator
```
Change the IP address by hand, then show the state.

#### Test 2: stop the operator
Stop the operator and wait until its pod is gone (`kubectl get pods -n netconf-operator`). Change the IP address by hand, then show the state: compare what the `GNodeB` says with what `network-check` says. Finally start the operator and show the state again.

#### Test 3: delete a Service
```bash
kubectl get service bologna-o-du -n ran
kubectl delete service bologna-o-du -n ran
kubectl get service bologna-o-du -n ran
```
Repeat the last command for a minute, and compare the `CLUSTER-IP` with the first one. Does the FQDN still work?

#### Test 4: scale a component to zero
```bash
kubectl scale deployment bologna-o-cu-cp -n ran --replicas=0
kubectl get deployment -n ran
```
Show the state. When you have written the result, go back to the healthy state:
```bash
kubectl scale deployment bologna-o-cu-cp -n ran --replicas=1
```

#### Test 5: delete a Deployment
```bash
kubectl delete deployment bologna-o-cu-cp -n ran
kubectl get deployment -n ran
```
Show the state, and compare the result with Test 4.

#### Test 6: an interface that does not exist
Open [netconf/assignment/gnodeb-wrong-interface.yaml](netconf/assignment/gnodeb-wrong-interface.yaml): `fh` of the O-DU has a new, valid address, and the O-DU also has a `backhaul` interface, which does not exist on an O-DU.
```bash
kubectl apply -f netconf/assignment/gnodeb-wrong-interface.yaml
```
Show the state. Is the new address of `fh` applied? Look also at `kubectl get network-attachment-definitions -n ran`: is `bologna-fh` still there? Then restart the O-DU while the error is still in the `GNodeB`:
```bash
kubectl delete pod -n ran -l network=bologna,device=o-du
kubectl get pods -n ran -l network=bologna,device=o-du -w      # Ctrl+C when it is Running
```
Does the new pod start, with which interfaces, and does it get its NETCONF configuration? What about the other two components? Then go back to the healthy state:
```bash
kubectl apply -f netconf/examples/gnodeb-bologna.yaml
```

#### Test 7: delete the GNodeB while the operator is stopped
Stop the operator and wait until its pod is gone. Then:
```bash
kubectl delete gnb bologna -n ran
```
If the command has not finished after 30 seconds, press Ctrl+C. Look at what is still there:
```bash
kubectl get gnb,deployment,service -n ran
kubectl get gnb bologna -n ran -o jsonpath='{.metadata.deletionTimestamp}{"  "}{.metadata.finalizers}'; echo
```
**Start the operator again** and look a second time:
```bash
kubectl get gnb,deployment,service -n ran
```
> Always start the operator again before you clean up.

### Final questions
- Which tests did the operator repair, and which not? Write one rule that explains all of them.
- In Test 2, can you trust the `status` of the `GNodeB`? Who writes it, and when?
- Why do Test 4 and Test 5 have different results? What would you add to the operator to change the result of Test 4?
- In Test 6, why is it useful that nothing is written on the O-DU? What is the disadvantage?
- In Test 7, what is a finalizer for? What would happen if you uninstalled the operator before deleting the `GNodeB`?

When you have finished, do the clean-up of [step 9](#9-clean-up) (the `GNodeB` is already gone).

---

## Assignment: A Second gNodeB and Maintenance Mode

In this assignment you create a second gNodeB, `milano`, and then add a new feature to the `GNodeB` resource: a **maintenance mode**. When a gNodeB is *paused*, the operator leaves its components alone, so that a technician can work on them by hand.

You only edit YAML files. The operator already knows what to do when a `GNodeB` is paused, but the CRD does not have that field yet: adding it is your job.

Write down what you observe at every step: you need it for the report.

### Preparation
You need the operator, the `GNodeB` `bologna` and the `netconf-client` pod of Module 2. If you already did the clean-up, repeat steps 1 to 4 of Module 2. All commands are run **on your machine**, from the root of the repository.

### Step 1: create a second gNodeB
```bash
cp netconf/examples/gnodeb-bologna.yaml netconf/examples/gnodeb-milano.yaml
```
Edit `gnodeb-milano.yaml`:
- change the name of the resource to `milano`
- `fh` and `backhaul` are **shared** with `bologna` (same bridges, `ran-fh` and `ran-backhaul`): two gNodeBs cannot use the same address there. Change `fh` of the `o-du` to `10.0.0.2/24`, `backhaul` of the `o-cu-cp` to `10.0.2.11/24` and `backhaul` of the `o-cu-up` to `10.0.2.12/24`
- leave the `f1-midhaul` addresses as they are, the same as `bologna`

Apply it:
```bash
kubectl apply -f netconf/examples/gnodeb-milano.yaml
kubectl get gnb -n ran -w      # Ctrl+C when milano is 3/3
kubectl get pods -n ran
kubectl exec -n neutralhost netconf-client -- network-check --namespace ran --prefix milano-
```
How many pods are there now? Did anything change for `bologna`?

Both gNodeBs reach the same core network:
```bash
kubectl exec -n ran deploy/core-network -- ping -c 2 10.0.2.1     # O-CU-CP of bologna
kubectl exec -n ran deploy/core-network -- ping -c 2 10.0.2.11    # O-CU-CP of milano
```
`10.0.1.2` is the `f1-midhaul` address of **two** O-CU-CPs, one in each gNodeB. Why is there no conflict? (Hint: `kubectl get network-attachment-definitions -n ran -o yaml | grep bridge`.)

### Step 2: ask for a feature that does not exist
Add `paused: true` to `gnodeb-milano.yaml`, under `spec:`
```yaml
spec:
  paused: true
  devices:
    ...
```
```bash
kubectl apply -f netconf/examples/gnodeb-milano.yaml
```
The error is long because it prints the whole resource: the important part is at the **end**. Read it. Who rejects the file, Kubernetes or the operator?

### Step 3: extend the CRD
Open `netconf/operator/helm-netconf-operator/crds/gnodeb-crd.yaml`, find `TODO (Assignment, step 3)` and replace it with the new field (indentation matters: `paused` must be aligned with `devices`):
```yaml
                paused:
                  type: boolean
```
Helm installs the files in `crds/` only the first time, so apply the CRD yourself, then retry:
```bash
kubectl apply -f netconf/operator/helm-netconf-operator/crds/gnodeb-crd.yaml
kubectl apply -f netconf/examples/gnodeb-milano.yaml
kubectl get gnb -n ran -w      # Ctrl+C when the phase of milano changes (it can take 20 seconds)
```
If `kubectl apply` prints a warning about a missing `last-applied-configuration` annotation, you can ignore it. What is the phase of `milano` now?

Extra: write `paused: hello` and read the error. Why is it rejected? Put `paused: true` back.

### Step 4: test the maintenance mode
Check that `milano` is `Paused` before you start.

Copy the file with the wrong address into the client, and send it to the O-DU of **both** gNodeBs (`f1-midhaul` becomes `10.9.9.9`):
```bash
kubectl cp netconf/assignment/. neutralhost/netconf-client:/tmp/assignment
kubectl exec -n neutralhost netconf-client -- netconf-console2 --port 830 --user admin --password admin --db running --host bologna-o-du.ran.svc.cluster.local --edit-config /tmp/assignment/wrong-ip.xml
kubectl exec -n neutralhost netconf-client -- netconf-console2 --port 830 --user admin --password admin --db running --host milano-o-du.ran.svc.cluster.local --edit-config /tmp/assignment/wrong-ip.xml
```
Wait one minute, then check both:
```bash
kubectl exec -n neutralhost netconf-client -- network-check --namespace ran --prefix bologna-
kubectl exec -n neutralhost netconf-client -- network-check --namespace ran --prefix milano-
```
(`command terminated with exit code 1` only means that `network-check` found a link that is not `OK`.)

Look at the operator logs: what do the cycles of `milano` contain now, compared with those of `bologna`?

Now set `paused: false` in `gnodeb-milano.yaml`, apply it, wait one minute and check `milano` again.

### Step 5: show the pause in `kubectl get`
Find `TODO (Assignment, step 5)` in the CRD and replace it with a new column, aligned with the others:
```yaml
        - name: Paused
          type: boolean
          jsonPath: .spec.paused
```
```bash
kubectl apply -f netconf/operator/helm-netconf-operator/crds/gnodeb-crd.yaml
kubectl get gnb -n ran
```
Why is the column empty for `bologna`?

### Step 6: delete the second gNodeB
```bash
kubectl delete gnb milano -n ran
kubectl get gnb,deployment,service,pods -n ran
```
Who deleted the pods of `milano`? Check that `bologna` is still `Ready`.

### What to hand in
- Your `gnodeb-milano.yaml` and `gnodeb-crd.yaml`
- The output of `kubectl get gnb` and `network-check` of step 4, with `paused: true` and with `paused: false`
- The answers to these questions:
  1. What did you have to write to get a second gNodeB? How would you have done it by hand, without the operator?
  2. When is the maintenance mode useful? What can go wrong if somebody forgets to turn it off?
  3. In step 4, what is the difference between `bologna` and `milano`? Explain it with the reconciliation loop.
  4. You added `paused` to the CRD. Would it work if the operator did not know this field? What if the operator knows it, but it is not in the CRD?

**Troubleshooting tips:**
- `unknown field "spec.paused"` after step 3: the CRD was not applied, or `paused` is not aligned with `devices`.
- `milano` is accepted but not `Paused`: check with `kubectl get pods -n netconf-operator` that the operator is running.
- `milano` does not exist but `bologna` changed: you forgot to change the name in the copy.

When you have finished, do the clean-up of [step 9](#9-clean-up).

---

## Resources


### Official Documentation & Resources
- [Kubernetes Documentation](https://kubernetes.io/docs/) — Official docs for all Kubernetes concepts and APIs
- [k0s Documentation](https://docs.k0sproject.io/latest/) — Lightweight Kubernetes distribution used in this course
- [Helm Documentation](https://helm.sh/docs/) — Kubernetes package manager and chart reference
- [Istio Documentation](https://istio.io/latest/docs/) — Service mesh for traffic management, security, and observability
- [Kiali Documentation](https://kiali.io/) — Istio observability and service mesh visualization

### Recommended Reading
- [Kubernetes Patterns](https://www.oreilly.com/library/view/kubernetes-patterns/9781492050285/) — Design patterns for cloud-native applications
- [Istio Up & Running](https://www.oreilly.com/library/view/istio-up-and/9781492043775/) — Practical guide to Istio service mesh

### Community Forums & Support
- [Kubernetes Slack](https://slack.k8s.io/) — Community chat and support
- [Istio Discuss](https://discuss.istio.io/) — Istio Q&A and community forum
- [Kiali Community](https://kiali.io/community/) — Kiali user and developer community

---

## Contributing


### How to Contribute
All contributions to improve this class material are welcome! You can:
- Submit pull requests for corrections, enhancements, or new modules
- Report issues or suggest improvements via GitHub Issues
- Share feedback and ideas in any form

### Reporting Issues
If you find any errors or have suggestions, please open an issue in this repository or contact the maintainer. Your feedback helps make this course better for everyone.

---

## Appendix A: Environment Setup

### Kubernetes Distribution: k0s

#### Overview of k0s
k0s is a modern, lightweight Kubernetes distribution designed for simplicity and flexibility. It is fully conformant, runs as a single binary, and is ideal for labs, edge, and production environments.

**Key features:**
- Single binary for easy installation and upgrades
- Minimal system requirements
- Supports all major Linux distributions and WSL2
- Built-in support for high availability and multi-node clusters

#### Why k0s for this class?
- Fast setup and minimal configuration
- Works well on laptops, VMs, and cloud instances
- Great for learning, prototyping, and real-world deployments

---

Follow these steps to prepare your environment for the labs:

### k0s setup

Depending on the status of your system, you have 3 cases shown below. 
Please consider which one suits your system better before running.

> The script requires sudo privileges and should be run from the repository root.

#### Case 1 - First install: setup k0s

To automate your lab environment setup and avoid common issues, use the unified script:

**Run the setup:**
   ```bash
   ./infra/k0s.sh setup
   ```
   This will stop Docker, clean up iptables, install and start k0s, and configure your kubeconfig.

   Optionally, enable shell completion and handy aliases for the current user:
   ```bash
   echo "source /usr/share/bash-completion/bash_completion" >> ~/.bashrc
   echo "source <(kubectl completion bash)" >> ~/.bashrc
   echo "source <(helm completion bash)" >> ~/.bashrc
   echo "alias k=kubectl" >> ~/.bashrc
   echo "complete -F __start_kubectl k" >> ~/.bashrc
   ```

#### Case 2 - Restart k0s after a reboot

> **Note**: To allow co-existance of Docker and k0s in the lab environment, Docker is only temporarily stopped from running and, at system restart, will start again.
This means that the above script disables k0s from starting at system boot.
In general, in production environments, only k0s (or Docker) would be installed and start at boot.

```bash
./infra/k0s.sh restart
```

#### Case 3 - Reset k0s to start from a clean environment

Should you want to start clean, you can use the below:

   ```bash
   ./infra/k0s.sh reset
   ```
   This will clean up any previous state and start fresh.

---

Thank you for participating in the Advanced Kubernetes class! Keep exploring, experimenting, and contributing to the Kubernetes ecosystem. Your curiosity and input drive the community forward.

---