# Advanced Kubernetes Class

## Table of Contents
1. [Course Overview](#course-overview)
2. [Prerequisites](#prerequisites)
3. [Quick Start](#quick-start-cloning-and-syncing-this-repository)
4. [Module 1: Helm](#module-1-helm)
5. [Module 2: Istio](#module-2-service-mesh)
6. [Module 3: Telemetry](#module-3-telemetry)
7. [Module 4: Operators](#module-4-custom-operator-lab-website-operator)
8. [Assignment: Log Rotation](#assignment-log-rotation)
   - [Bonus Assignment: Telemetry](#bonus-assignment-telemetry)
9. [Resources](#resources)
10. [Contributing](#contributing)
11. [Appendix A: Kubernetes Distribution (k0s)](#appendix-a-environment-setup)

---

## Course Overview

This class is designed for users who want to deepen their understanding of Kubernetes and its ecosystem. The course combines theory with hands-on labs to ensure practical experience.

### Objectives
- Master advanced Kubernetes concepts and tools
- Deploy, manage, and customize applications using Helm and existing charts
- Set up and extend telemetry and observability for clusters and applications
- Integrate and operate Istio as a service mesh for traffic management and security
- Work with operators to automate and extend cluster functionality
- Analyze, visualize, and alert on application and infrastructure metrics using Prometheus and Grafana

### Learning Outcomes
By the end of this course, you will be able to:
- Use Helm to package, deploy, and manage applications
- Deploy a Kubernetes operator and handle its custom resources to actionate its reconciliation loop 
- Monitor and observe clusters using telemetry tools (Prometheus, Grafana)
- Deploy and manage Istio for traffic management, security, and observability

### Course Structure
The course is divided into modules, each focusing on a key advanced concept:
1. Helm
2. Istio
3. Telemetry (Prometheus, Grafana)
4. Operators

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
   git clone https://github.com/lorenzobassi96/advanced-kubernetes.git######################################################################################################################################################################################### TO BE CHANGED
   cd advanced-kubernetes
   ```
2. **Keep your local copy up to date:**
   ```bash
   git pull
   ```
   Run this command regularly to fetch the latest updates and improvements.

---

## Module 1: Helm

### Introduction to Helm
Helm is the package manager for Kubernetes. It simplifies the deployment and management of applications by using charts, which are collections of files describing a related set of Kubernetes resources. Helm helps you:
- Install, upgrade, and uninstall applications easily
- Manage complex Kubernetes manifests as reusable templates
- Share and reuse application definitions via public or private chart repositories

**Key Concepts:**
- **Chart:** A Helm package containing all resource definitions
- **Release:** An instance of a chart running in a Kubernetes cluster
- **Values:** Customizable configuration for charts
- **Repository:** A collection of published charts

### Installing Helm
In this lab we will refer to Helm 4. Helm 3 would work well too, in case you are used to that already.

Refer to the installation instructions below:
```bash
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-4 | VERIFY_CHECKSUM=false bash
```

> **Note**: *VERIFY_CHECKSUM=false* is set because most WSL instances do not have complete openssl suites installed. In a production environment, *VERIFY_CHECKSUM* must be set to true (i.e. default option for the Helm install script).
If you are curious, you can try forcing *VERIFY_CHECKSUM=true* and in case the installation fails because of openssl, install it with the following:
	- Debian / Ubuntu - ```apt update && apt install openssl -y``` 
	- Red Hat / Fedora / CentOS - ```dnf install openssl -y```

After installation, verify with:
```bash
helm version
```

### Helm Reference Commands 
Helm charts can be created from scratch or downloaded from repositories. Common operations include:
- Creating a new chart: `helm create <chart-name>`
- Installing a chart: `helm install <release-name> <chart>`
- Upgrading a release: `helm upgrade <release-name> <chart>`
- Uninstalling a release: `helm uninstall <release-name>`
- Listing releases: `helm list`

### Helm Chart Folder Structure (What’s Inside `helm/`)
This repository includes already a helm chart in the helm/ folder.
While the helm chart can be packaged and distributed through a centralized registry, in this example it is provided in the helm/ folder to allow you to explore what this chart is doing file by file.

A typical Helm chart folder contains:
- `README.md` — (Optional) Documentation for the chart
- `Chart.yaml` — Metadata about the chart (name, version, description)
- `values.yaml` — Default configuration values (can be overridden with `--set` or custom files)
- `templates/` — Directory containing Kubernetes manifest templates (e.g., `deployment.yaml`, `service.yaml`, `configmap.yaml`). These files define the resources for your application and are dynamically rendered using values from `values.yaml` and any `--set` parameters provided during installation.

When you run `helm install ... helm/`, Helm dynamically renders all templates using your configuration values, then applies the resulting manifests to the Kubernetes API (equivalent of several *kubectl apply -f file.yaml* operations). 
This automates what would otherwise be a manual, error-prone process of editing and applying each file in `templates/` individually—an approach that quickly becomes unmanageable for large or complex applications.
You can customize deployments by editing `values.yaml`, passing parameters with `--set`, or modifying the files in `templates/`.

### Exercise 1: Hands-on Helm 
- Objective: Deploy a custom app using a local Helm chart
- Steps:
  1. Using the locally provided Helm chart we can install the custom nginx application:
	  ```bash
	  helm install ciao-app helm/ --set customText="ciao" -n ciao-app --create-namespace
	  ```
  2. Install another version of the application:
	  ```bash
	  helm install hello-app helm/ --set customText="hello" -n hello-app --create-namespace
	  ```
  3. Verify deployment:
	  ```bash
	  kubectl get pods -n ciao-app
	  kubectl get pods -n hello-app
	  helm list -n ciao-app
	  helm list -n hello-app
	  ```

  4. Check that the custom variables have been deployed correctly in the webserver applications:
	  ```bash
	  ciaoIP=$(kubectl get po -n ciao-app -o jsonpath="{.items[*].status.podIP}")
	  curl $ciaoIP

	  helloIP=$(kubectl get po -n hello-app -o jsonpath="{.items[*].status.podIP}")
	  curl $helloIP
	  ```

#### Bonus: Modify the Custom Chart
- Objective: Take the custom Helm chart and change the title of the webpage. You should be able to do it by just changing two lines.
- Steps:
	1. Modify *helm/values.yaml* to include a new line *customPage*. Use *customText* as an example.
	3. Customize the *templates/configmap.yaml* by including the variable *customPage* between *<title>* and *</title>*. Use the line with `<h1>{{ .Values.customText }}</h1>` as an example.
	4. Install with
		```bash
		helm install goodbye-app helm/ --set customPage="Goodbye" --set customText="goodbye" -n goodbye-app --create-namespace
		```
	   and verify the applied changes worked with:
	   ```bash
	   goodbyeIP=$(kubectl get po -n goodbye-app -o jsonpath="{.items[*].status.podIP}")
	   curl $goodbyeIP
	   ```

#### Uninstall and Cleanup
- Objective: Remove releases and clean up resources
- Steps:
	1. Uninstall releases
		```bash
		helm uninstall -n ciao-app ciao-app
		helm uninstall -n hello-app hello-app
		helm uninstall -n goodbye-app goodbye-app
		kubectl delete ns ciao-app
		kubectl delete ns hello-app
		kubectl delete ns goodbye-app
		```
	2. Verify resource removal

---

### Helm Recap: Why Helm Is Essential

Helm is a powerful tool for Kubernetes application deployment and management. It allows you to:
- Package complex applications as reusable charts
- Parameterize deployments for different environments and use cases
- Upgrade, rollback, and manage releases with ease
- Share and reuse application definitions across teams

**General Kubernetes Usefulness:**
Helm simplifies the deployment of any Kubernetes app, making it easy to customize, replicate, and maintain applications at scale. It is the de facto standard for managing Kubernetes workloads in production.

**Telco Environment Example:**
In telecommunications (telco) environments, Helm is especially valuable. For example, a single Helm chart ("recipe") for a 5G RAN Central Unit (CU) can deploy either a CU-Control Plane (CU-CP) or a CU-User Plane (CU-UP) simply by setting different parameters. This flexibility enables:
- Rapid adaptation to different network functions
- Consistent deployment practices for complex, multi-component systems
- Easier automation and lifecycle management for NFV and SDN workloads

*Helm empowers both developers and operators to deliver reliable, repeatable, and customizable Kubernetes deployments—whether for web apps, microservices, or advanced telco workloads.*

---

## Module 2: Service Mesh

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

	  > **Note:** Installing Istio also registers the `istio` **GatewayClass**, which is required by the optional [Gateway API section](#optional-expose-prometheus-and-grafana-with-the-gateway-api) of Module 3. If you previously uninstalled Istio (e.g. via `istioctl uninstall --purge`), the GatewayClass is removed too, so you must re-run `istioctl install --set profile=minimal -y` before creating any `Gateway` resource.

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

## Module 3: Telemetry

### Introduction to Telemetry in Kubernetes

Telemetry refers to the collection, processing, and visualization of metrics, logs, and traces from applications. In Kubernetes clusters, where microservices are generally deployed, telemetry is essential for monitoring cluster health, troubleshooting issues, and optimizing performance. This module builds on previous Istio/Kiali exercises and guides you through setting up a production-like observability stack using Helm.

**Key Concepts:**

- **Metrics:** Quantitative data about resource usage and application performance (e.g., CPU, memory, request rates). Collected by Prometheus.
- **Logs:** Textual records of events and errors from containers and system components. Aggregated by tools like Loki.
- **Traces:** Distributed request flows across microservices, useful for debugging and performance analysis. Visualized with Jaeger or Tempo.
- **Dashboards:** Visualizations of metrics and logs for quick insights, typically created in Grafana.

### Common Tools

- **Prometheus:** The de facto standard for metrics collection and storage in Kubernetes. Scrapes metrics from cluster components and applications.
- **Grafana:** Visualization and dashboarding tool. Connects to Prometheus and other data sources to create interactive dashboards.
- **Loki:** Log aggregation system designed for Kubernetes. Integrates with Grafana for unified metrics and logs.
- **Jaeger/Tempo:** Distributed tracing tools that help visualize request flows across microservices. Useful for debugging latency and dependencies.

### Exercise 1: Installing Prometheus and Grafana

We already installed Prometheus and Grafana when working with [Istio and Kiali](#module-2-istio). In this exercise, we install them officially through Helm to simulate a production setup and explore advanced configuration options. This approach allows for easier upgrades, customizations, and integration with CI/CD pipelines.

Refer to the official documentation for advanced options and best practices.

**Quick install using Helm:**

```bash
# Add the official Helm repository
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Install Prometheus (in its own namespace)
helm install prometheus prometheus-community/prometheus -n prometheus --create-namespace --set server.persistentVolume.enabled=false --set server.service.nodePort=30303 --set server.service.type=NodePort --set alertmanager.persistence.enabled=false --set prometheus-node-exporter.hostRootFsMount.enabled=false

# Install Grafana (in its own namespace)
helm install grafana grafana/grafana -n grafana --create-namespace --set adminPassword=admin --set service.type=NodePort --set service.nodePort=30405
```

> **Security Note:** The default Grafana credentials are `admin` / `admin`. Change these in production environments to prevent unauthorized access.

Prometheus and Grafana live in two separate namespaces (`prometheus` and `grafana`), so every command that targets them needs the `-n` flag.

Verify installation:

```bash
kubectl get pods -n prometheus
kubectl get pods -n grafana
helm list -A
```

If Prometheus and Grafana pods are not running, check their logs and events:
```bash
kubectl logs <pod-name> -n <namespace>
kubectl describe pod <pod-name> -n <namespace>
```

Retrieve how to access Prometheus and Grafana services:

```bash
# Get the Prometheus server URL by running these commands in the same shell:
export PNODE_PORT=$(kubectl get --namespace prometheus -o jsonpath="{.spec.ports[0].nodePort}" services prometheus-server)
export PNODE_IP=$(kubectl get nodes -o jsonpath="{.items[0].status.addresses[0].address}")
echo "Prometheus UI: http://$PNODE_IP:$PNODE_PORT"

# Get the Grafana URL to visit by running these commands in the same shell:
export GNODE_PORT=$(kubectl get --namespace grafana -o jsonpath="{.spec.ports[0].nodePort}" services grafana)
export GNODE_IP=$(kubectl get nodes -o jsonpath="{.items[0].status.addresses[0].address}")
echo "Grafana UI: http://$GNODE_IP:$GNODE_PORT"
```

If you cannot access the UIs, check that your cluster nodes are reachable and that NodePort services are correctly exposed.

> **WSL2 note:** the cluster runs inside the WSL virtual machine, so `PNODE_IP` is the WSL IP address (it changes every time WSL restarts, so re-run the commands above after a reboot). It is normally reachable from the Windows browser, but `localhost:<nodePort>` is not guaranteed to work. If the IP does not respond, use a port-forward and open `localhost` instead (keep each command running in its own terminal):
> ```bash
> kubectl port-forward -n prometheus svc/prometheus-server 9090:80   # http://localhost:9090
> kubectl port-forward -n grafana svc/grafana 3000:80                # http://localhost:3000
> ```

### Exercise 2: Setting Up Telemetry in Grafana

- Objective: Configure Prometheus to collect metrics from your Kubernetes cluster and visualize them in Grafana using ready-made dashboards.
- Steps:
  1. **Prerequisites**
	  - Prometheus and Grafana are installed (see [Exercise 1](#exercise-1-installing-prometheus-and-grafana)).
	  - You have access to your cluster via `kubectl`.
	  - Helm is installed and configured (see [Module 1](#module-1-helm)).

  2. **Ensure Prometheus Is Scraping Cluster Metrics**
	  - Prometheus should be configured to scrape metrics from Kubernetes components. If you installed Prometheus using the official Helm chart, default scrape configs are included and you do not need to do anything.
	  - To verify, open the Prometheus UI and check the "Targets" page (or simply, hit the following). 
	  All expected Kubernetes endpoints should be listed as "up".
	  	```bash
	  	echo "Prometheus UI - Targets: http://$PNODE_IP:$PNODE_PORT/targets"
	  	```

  3. **Access Prometheus and Grafana UIs**
	  - Use the commands above to retrieve the NodePort URLs. Open the Grafana URL in your browser.
	  - Default login: `admin` / `admin` (unless changed during install).
	  - You can also retrieve the actual Grafana credentials from the `grafana` secret:
		```bash
		# Grafana username
		kubectl get secrets grafana -n grafana -o json | jq -r '.data."admin-user"' | base64 -d

		# Grafana password
		kubectl get secrets grafana -n grafana -o json | jq -r '.data."admin-password"' | base64 -d
		```

  4. **Add Prometheus as a Data Source in Grafana**
	  - In Grafana, go to **Connection → View configured data sources → Add data source**.
	  - Select **Prometheus**.
	  - Set the URL to the in-cluster address of the Prometheus Service. Since Prometheus lives in a different namespace than Grafana, the short name `prometheus-server` is not enough: use the full DNS name `http://prometheus-server.prometheus.svc.cluster.local` (format: `<service>.<namespace>.svc.cluster.local`).
	  - Click **Save & Test**. It should return that Prometheus was successfully queried.

  5. **Import Kubernetes Monitoring Dashboards**
	  - This step is done in the **Grafana** UI (not Prometheus). Import each dashboard listed below as follows:
		 1. Go to **Dashboards → Create Dashboard**, then click **Import dashboard**.
		 2. Enter the dashboard ID (see below) and click **Load**.
		 3. Select your Prometheus data source.
		 4. Click **Import**.
	  - Ready-made dashboards for cluster and node monitoring:
	  - **Kubernetes Cluster Monitoring Dashboard:**
		 - Dashboard ID: `6417`
		 - Source: https://grafana.com/grafana/dashboards/6417
	  - **Node Exporter Full Dashboard:**
		 - Dashboard ID: `1860`
		 - Source: https://grafana.com/grafana/dashboards/1860
	  - You should now be able to visualize the dashboards and the metrics being collected.

  6. **Explore Cluster Metrics**
	  - Open the imported dashboards.
	  - Review metrics such as CPU, memory, pod status, and node health.
	  - Use filters and time ranges to analyze cluster performance.

  7. **Customize Dashboards and Alerts**
	  - Add panels for custom metrics.
	  - Set up alerts for critical conditions (e.g., high CPU, pod failures).

  **Troubleshooting tips:**
  - If Prometheus targets are not showing up or are down, check the Prometheus configuration and pod logs.
  - If Grafana login fails, reset the admin password using Helm or check the pod logs for errors.
  - If NodePort services are not accessible, verify your cluster networking and firewall settings.

---

### Telemetry Recap: Why Telemetry Is Essential

Telemetry in Kubernetes provides deep visibility into cluster and application health, enabling proactive monitoring, troubleshooting, and optimization. By collecting metrics, logs, and traces, you gain actionable insights for both development and operations.

**Key Benefits:**
- Monitor resource usage and application performance in real time
- Detect and troubleshoot issues before they impact users
- Visualize cluster health and trends with dashboards
- Set up alerts for critical conditions (e.g., high CPU, pod failures)
- Support capacity planning and scaling decisions

**General Kubernetes Usefulness:**
Telemetry tools like Prometheus and Grafana are foundational for:
- Observing workloads and infrastructure
- Ensuring reliability and availability
- Enabling data-driven operations and automation
- Integrating with service mesh (Istio) and other observability stacks

**Telco/Enterprise Example:**
In telco and enterprise environments, telemetry is vital for:
- Monitoring network functions and service quality
- Meeting SLAs and compliance requirements
- Rapidly diagnosing and resolving incidents
- Supporting multi-tenant and large-scale deployments

**Lab Takeaway:**
By completing the telemetry module, you learned how to:
- Install and configure Prometheus and Grafana in Kubernetes
- Expose and scrape custom application metrics
- Build and customize Grafana dashboards for real-time insights
- Integrate telemetry with service mesh and other tools
- Use monitoring data to drive operational decisions and improvements

Telemetry is a cornerstone of modern cloud-native operations, empowering teams to deliver robust, observable, and resilient services.

---

### Optional: Expose Prometheus and Grafana with the Gateway API

Instead of exposing each service on its own NodePort, we can put both UIs behind a single entry point and route them by path: `/prometheus` and `/grafana`. To do this we use the **Kubernetes Gateway API**, the modern successor of the Ingress API. Since Istio was already installed in [Module 2](#module-2-service-mesh), we reuse it as the Gateway API implementation (`gatewayClassName: istio`). To give the Gateway a real external IP (instead of a NodePort) we install **MetalLB**, a software load balancer for bare-metal / self-managed clusters like k0s.

> **Note:** The Gateway API defines resources such as `Gateway` (the entry point / listener) and `HTTPRoute` (the routing rules). These CRDs are **not** shipped with k0s by default, so we install them first.

1. **Install the Gateway API CRDs (missing in k0s):**
	 - This applies the standard channel CRDs (`GatewayClass`, `Gateway`, `HTTPRoute`, ...). The command is idempotent and skips the install if the CRDs are already present.
	 ```bash
	 kubectl get crd gateways.gateway.networking.k8s.io >/dev/null 2>&1 || \
	   kubectl apply -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.2.1/standard-install.yaml
	 ```
	 Verify they are registered:
	 ```bash
	 kubectl get crd | grep gateway.networking.k8s.io
	 ```

2. **Install MetalLB (software LoadBalancer for k0s):**
	 - k0s has no cloud provider, so `LoadBalancer` Services stay `<pending>` forever. MetalLB fills that gap by assigning real IPs from a pool you control.
	 ```bash
	 kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/v0.14.8/config/manifests/metallb-native.yaml
	 kubectl wait --namespace metallb-system \
	   --for=condition=ready pod \
	   --selector=app=metallb \
	   --timeout=120s
	 ```
	 - Then give MetalLB a pool of addresses to hand out. The range must be in the **same subnet as your nodes**, so first work out that subnet and pick a few free addresses in it.

	 **How to derive the address (e.g. `172.24.223.240`):**
	 ```bash
	 # 1. Read the node INTERNAL-IP and its CIDR prefix
	 kubectl get nodes -o wide          # e.g. INTERNAL-IP = 172.24.222.74
	 ip -4 addr show eth0 | grep inet   # e.g. inet 172.24.222.74/20  -> prefix /20

	 # 2. Compute the subnet range from that IP/prefix
	 #    172.24.222.74/20  ->  network 172.24.208.0  ->  broadcast 172.24.223.255
	 ipcalc 172.24.222.74/20 2>/dev/null || \
	   python3 -c "import ipaddress,sys; n=ipaddress.ip_interface('172.24.222.74/20').network; print('network',n.network_address,'broadcast',n.broadcast_address)"
	 ```
	 - Pick a small range near the **top** of the subnet (just below the broadcast address) that is unlikely to be used by DHCP — e.g. `172.24.223.240-172.24.223.250`. The single address you pin for the Gateway in step 4 (`172.24.223.240`) is simply the **first address of this pool**.
	 - Edit [telemetry/metallb-pool.yaml](telemetry/metallb-pool.yaml) so the `addresses` range matches what you computed, then apply it:
	 ```bash
	 kubectl apply -f telemetry/metallb-pool.yaml
	 ```
	 > **WSL2 note:** the node IP (and therefore this subnet) can change when WSL restarts. If the endpoints stop working after a reboot, recompute the subnet and update the pool range, the Gateway `spec.addresses`, and the Prometheus `server.baseURL` to the new first address.

3. **Reconfigure Prometheus and Grafana to serve under a sub-path:**
	 - Serving an app under `/prometheus` or `/grafana` requires telling the app its base path; otherwise internal redirects and static assets (CSS/JS) break. We update the two releases in place with `helm upgrade --reuse-values`.
	 - Prometheus additionally needs its full **external URL** (`--web.external-url`, set via `server.baseURL`); otherwise its UI redirects to `/query` at the root and loses the `/prometheus` prefix (you would get a 404). Use the IP you pinned for the Gateway in [telemetry/gateway.yaml](telemetry/gateway.yaml).
	 ```bash
	 # Grafana served under /grafana
	 helm upgrade grafana grafana/grafana -n grafana --reuse-values \
	   --set "grafana\.ini.server.serve_from_sub_path=true" \
	   --set "grafana\.ini.server.root_url=%(protocol)s://%(domain)s/grafana"

	 # Prometheus served under /prometheus (route-prefix + external-url)
	 # Replace 172.24.223.240 with the IP you pinned in telemetry/gateway.yaml
	 helm upgrade prometheus prometheus-community/prometheus -n prometheus --reuse-values \
	   --set server.prefixURL=/prometheus \
	   --set server.baseURL=http://172.24.223.240/prometheus
	 ```
	 > After this change, Grafana no longer answers on `/` — it expects the `/grafana` prefix. The same applies to Prometheus and `/prometheus`.

4. **Create the Gateway (entry point):**
	 - Istio auto-provisions a Deployment and a `LoadBalancer` Service for this `Gateway`. Thanks to MetalLB, that Service gets a real external IP. We pin it via `spec.addresses` so Prometheus' external URL stays stable — adjust that value to a free address from your pool (see [telemetry/gateway.yaml](telemetry/gateway.yaml)).
	 ```bash
	 kubectl apply -f telemetry/gateway.yaml
	 ```

5. **Create the HTTPRoutes for each path:**
	 - Each route forwards a path prefix to the corresponding backend Service (they live in the `prometheus` and `grafana` namespaces and listen on port `80`). The routes are in the `default` namespace, next to the Gateway, so a route pointing to a Service in another namespace is only allowed if that namespace explicitly agrees: this is what a **ReferenceGrant** does. The routes and the two grants are defined in [telemetry/httproutes.yaml](telemetry/httproutes.yaml).
	 ```bash
	 kubectl apply -f telemetry/httproutes.yaml
	 ```

6. **Verify and access:**
	 - Check that the Gateway is `Programmed` and the routes are accepted, then read the external IP that MetalLB assigned to the auto-provisioned `telemetry-gateway-istio` Service.
	 ```bash
	 kubectl get gateway telemetry-gateway
	 kubectl get httproute
	 kubectl get svc telemetry-gateway-istio   # EXTERNAL-IP should be from your MetalLB pool

	 export GW_IP=$(kubectl get svc telemetry-gateway-istio -o jsonpath="{.status.loadBalancer.ingress[0].ip}")
	 echo "Prometheus: http://$GW_IP/prometheus"
	 echo "Grafana:    http://$GW_IP/grafana"
	 ```

**Troubleshooting tips:**
- If the `Gateway` stays `Not Programmed`, ensure the Gateway API CRDs are installed (step 1) and that Istio is running (`kubectl get pods -n istio-system`).
- If `telemetry-gateway-istio` shows `EXTERNAL-IP: <pending>`, MetalLB is missing or its pool is wrong: verify the pods in `metallb-system` are running and that the pool range in [telemetry/metallb-pool.yaml](telemetry/metallb-pool.yaml) matches your node subnet.
- If a page loads but assets are broken or you get redirect loops, re-check the sub-path settings in step 3 (`serve_from_sub_path` / `root_url` for Grafana, `server.prefixURL` for Prometheus).
- Inspect route status with `kubectl describe httproute grafana` and `kubectl describe httproute prometheus`. If a route shows `RefNotPermitted`, the ReferenceGrant in the backend namespace is missing (`kubectl get referencegrant -A`).

**Clean up (optional):**
Tear down in reverse order of creation — routes and gateway first, then the Helm releases, and finally MetalLB and the Gateway API CRDs if you no longer need them.
```bash
# 1. Gateway API resources
kubectl delete -f telemetry/httproutes.yaml
kubectl delete -f telemetry/gateway.yaml

# 2. Helm releases (Prometheus + Grafana)
helm delete grafana prometheus

# 3. MetalLB (pool first, then the controller/speaker)
kubectl delete -f telemetry/metallb-pool.yaml
kubectl delete -f https://raw.githubusercontent.com/metallb/metallb/v0.14.8/config/manifests/metallb-native.yaml

# 4. (optional) Gateway API CRDs
kubectl delete -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.2.1/standard-install.yaml
```

---

## Module 4: Custom Operator Lab (Hello Operator)


### Overview
This module introduces Kubernetes operators by deploying a custom operator written in Python with the Kopf framework. Operators are controllers that automate complex tasks in Kubernetes, such as managing stateful applications, backups, upgrades, and custom workflows. They extend Kubernetes with domain-specific logic.

#### Why Kopf?
Kopf is a Python framework that makes writing Kubernetes operators simple and approachable. It abstracts away much of the boilerplate required for custom controllers, allowing you to focus on your business logic.
Note: While Kopf makes operator development accessible in Python, the majority of production-grade Kubernetes operators are written in Go, which is the native language of Kubernetes and its ecosystem. Python is great for learning and rapid prototyping, but Go is preferred for performance, maintainability, and community support in large-scale deployments.

#### What is the Website Operator?
Creating a website on Kubernetes normally means writing a ConfigMap (the page), a Deployment (nginx) and a Service by hand. The Website operator hides all of this behind a **single custom resource** of type `Website`, which is clearly not a default Kubernetes resource:

```yaml
apiVersion: unibo.it/v1
kind: Website
metadata:
  name: demo
spec:
  title: "My first site"
  message: "Created by an operator!"
  color: "lightblue"
```

For every `Website` the operator creates and keeps in sync a ConfigMap, a Deployment and a Service. If somebody deletes or changes them by hand, the operator puts them back as described in the `Website` (this is the **reconciliation loop**).

This module demonstrates:
- What a CRD is and how it defines the "shape" of a custom resource
- How an operator reacts to Kubernetes resources and reconciles the desired state
- How RBAC limits what an operator can do
- How to package and deploy an operator with Helm

### Learning Objectives
- Understand the operator pattern in Kubernetes and its real-world applications
- Deploy an operator and its CRD with Helm
- Create custom resources and observe the reconciliation loop
- Extend a CRD to expose new features of the operator (replicas, logging sidecar)

### Lab Steps

#### 1. Install the Operator with Helm
```bash
helm install website-operator operator/helm-website-operator --set image.tag=2026 -n website-operator --create-namespace
```
*This also applies the CRD found in `operator/helm-website-operator/crds/`.*

> **Why `--set image.tag=2026`?** The default values of the chart (`operator/helm-website-operator/values.yaml`) use the image tag `latest`. For this class you must override that value at install time to use the tag `2026`. Any value of `values.yaml` can be overridden this way, without editing the file.

> **What is a CRD?**
> A Custom Resource Definition (CRD) extends the Kubernetes API with a new resource type, such as `Website`. It describes which fields the new resource has (its *schema*). The CRD alone does nothing: the **operator** is the program that watches these resources and acts on them.

Check the operator pod and the new resource type:
```bash
kubectl get pods -l app=website-operator -n website-operator
kubectl get crd websites.unibo.it
```

#### 2. Create your first website
```bash
kubectl apply -f operator/examples/website-demo.yaml -n website-operator
kubectl get websites -n website-operator
```
(`ws` is a shortcut for `websites`.) After a few seconds the `READY` column shows `1/1`.

Look at what the operator created for you:
```bash
kubectl get configmap,deployment,service,pods -l app=website -n website-operator
```
Open the website. Either use the ClusterIP of the service (in the `website-operator` namespace):
```bash
CLUSTER_IP=$(kubectl get svc demo -n website-operator -o jsonpath='{.spec.clusterIP}')
curl http://$CLUSTER_IP
```
or forward a local port and open <http://localhost:8080> in your browser:
```bash
kubectl port-forward svc/demo 8080:80 -n website-operator
```

#### 3. Watch the reconciliation loop
Read the operator logs:
```bash
kubectl logs -l app=website-operator -n website-operator
```

Now change the website: edit `message` or `color` in `operator/examples/website-demo.yaml` and run `kubectl apply -f operator/examples/website-demo.yaml -n website-operator` again. The page changes without you touching nginx.

Then try to break it. Delete the Deployment by hand and wait about 20 seconds:
```bash
kubectl delete deployment demo -n website-operator
kubectl get deployment demo -w -n website-operator
```
The operator puts it back. This is what makes operators powerful: you declare *what* you want, the operator takes care of *how* to keep it true.

#### 4. Exercise: more replicas (modify the CRD)
Add `replicas: 3` under `spec:` in `operator/examples/website-demo.yaml` and apply it:
```bash
kubectl apply -f operator/examples/website-demo.yaml -n website-operator
```
Kubernetes rejects it with an error like `unknown field "spec.replicas"`. The CRD schema does not know the field yet, so it is not allowed.

Open `operator/helm-website-operator/crds/website-crd.yaml`, find the `TODO (Step 2)` comment and replace it with the following (indentation matters: it must be aligned with `title`, `message` and `color`):
```yaml
                replicas:
                  type: integer
                  minimum: 1
                  maximum: 5
```
Helm installs the files in `crds/` only the first time, so apply the CRD yourself, then retry:
```bash
kubectl apply -f operator/helm-website-operator/crds/website-crd.yaml
kubectl apply -f operator/examples/website-demo.yaml -n website-operator
kubectl get websites -n website-operator
kubectl get pods -l app=website,website=demo -n website-operator
```
You should now see three pods. The operator already knew how to handle `replicas`: the CRD was the only missing piece.

Extra: set `replicas: 10` and read the error message. Why is it rejected?

#### 5. Exercise: logging sidecar (modify the CRD)
The operator can also add a **sidecar container** to every pod of the website. A sidecar is a second container running next to nginx in the same pod. Here nginx writes its access log to a file and the sidecar prints it with `tail -F`, so that you can read it with `kubectl logs -n website-operator`.

Do the same as in Step 4: find `TODO (Step 3)` in the CRD and add the `logging` field:
```yaml
                logging:
                  type: object
                  properties:
                    enabled:
                      type: boolean
```
Apply the CRD, then add this to `spec:` of your `Website` and apply it:
```yaml
  logging:
    enabled: true
```
Check that each pod now has 2 containers (`READY 2/2`), generate some visits and read the access log of the sidecar:
```bash
kubectl get pods -l app=website,website=demo -n website-operator
POD=$(kubectl get pods -l app=website,website=demo -o jsonpath='{.items[0].metadata.name}' -n website-operator)
POD_IP=$(kubectl get pod $POD -o jsonpath='{.status.podIP}' -n website-operator)
for i in 1 2 3; do curl -s -o /dev/null http://$POD_IP; done
kubectl logs $POD -c log-sidecar -n website-operator
```

#### 6. Clean Up
```bash
kubectl delete websites --all -n website-operator
helm uninstall website-operator -n website-operator
kubectl delete crd websites.unibo.it
```
Note that everything the operator created (ConfigMap, Deployment, Service) disappears together with the `Website`: the operator marks them as "owned" by it.

**Troubleshooting tips:**
- If the operator pod does not start, check its logs and events:
	```bash
	kubectl logs -l app=website-operator -n website-operator
	kubectl describe pod -l app=website-operator -n website-operator
	```
- If nothing is created, ensure the operator is running and the `Website` was applied without errors.
- If you see RBAC errors in the operator logs, review `operator/helm-website-operator/templates/rbac.yaml`.

### Operator Recap: Why Operators Matter

Kubernetes operators automate the management of complex applications and resources by extending the Kubernetes API with custom controllers. Operators continuously reconcile the desired state (as defined in custom resources) with the actual state in the cluster.

**Key Benefits:**
- Automate routine tasks (deploy, update, backup, scale, heal)
- Enable custom logic for application lifecycle management
- Integrate domain-specific knowledge into cluster operations
- Improve reliability and reduce manual intervention

**Telco/Enterprise Example:**
In telco and enterprise environments, operators can manage network functions, databases, or middleware, ensuring high availability, automated failover, and seamless upgrades.

**Lab Takeaway:**
You deployed an operator, used a CRD to create a website with one small YAML, watched the operator heal what you deleted, and extended the CRD to scale the site and add a logging sidecar. Operators are widely used in production Kubernetes environments to turn operational knowledge into code.

---

## Assignment: Log Rotation

**Objective:** Your websites now write access logs, and logs only grow. Clean them up periodically in **three different ways**, check that each one works, and then compare them.

| Part | Who runs the rotation | Where it is defined |
|------|-----------------------|---------------------|
| 1 | `cron` on your Linux machine | a line in your `crontab` |
| 2 | a Kubernetes **CronJob** that you write | a YAML file you apply |
| 3 | a Kubernetes **CronJob** created by the **operator** | one field of the `Website` |

All three do the same thing: find the pods of the website and empty their access log with `kubectl exec`. What changes is **where** the automation lives and **who** has to set it up.

**Prerequisites:**
- The operator is installed and a `Website` named `demo` is running in the `website-operator` namespace with `replicas: 2` and `logging.enabled: true` (end of [Module 4](#module-4-custom-operator-lab-website-operator))
- Commands are run from the root of the repository, cloned in your home directory (`~/advanced-kubernetes`)

### Step 0: Generate some traffic

The access log is empty without visitors. Start a pod that visits the `demo` website every 2 seconds:
```bash
kubectl apply -f assignment/traffic-generator.yaml -n website-operator
```
Check that the log is growing (it prints a new line every 2 seconds, Ctrl+C to stop):
```bash
POD=$(kubectl get pods -l app=website,website=demo -o jsonpath='{.items[0].metadata.name}' -n website-operator)
kubectl logs $POD -c log-sidecar -f -n website-operator
```

**How to check that a rotation happened (all parts).** Count the lines in the access log of a pod: the number grows by about one line every 2 seconds and drops back to (almost) zero after each rotation.
```bash
kubectl exec $POD -c nginx -n website-operator -- wc -l /var/log/nginx/access.log
```

Do the three parts **in order**, and stop each one before starting the next, so that you always know who did the rotation.

### Part 1: Linux cron (outside Kubernetes)

`cron` is the classic Linux scheduler: a background service that runs commands at fixed times. Each user has a **crontab**, a list of lines in the form `<schedule> <command>`. A schedule has 5 fields: `minute hour day-of-month month day-of-week`. For example `*/5 * * * *` means *every 5 minutes*, and `0 3 * * *` means *every day at 03:00*.

1. **Install and start cron** (it is not installed by default on Debian/Ubuntu):
	```bash
	sudo apt-get update && sudo apt-get install -y cron
	sudo service cron start
	sudo service cron status
	```
	> **WSL note:** WSL does not always start services by itself. After `wsl --shutdown` or a reboot of Windows, run `sudo service cron start` again, otherwise nothing will be executed.

2. **Look at the script** [assignment/host-log-rotator.sh](assignment/host-log-rotator.sh). It runs on your machine and uses your `kubectl` to reach the cluster. Note the `PATH` and `KUBECONFIG` lines: cron starts commands with an almost empty environment, and without them `kubectl` would not be found. Run it once by hand to check that it works:
	```bash
	./assignment/host-log-rotator.sh
	```

3. **Schedule it.** Open your crontab (the first time you may be asked to choose an editor: `nano` is the simplest):
	```bash
	crontab -e
	```
	Add this line at the end, replacing `TODO` with a schedule that runs **every minute**, then save and exit:
	```
	TODO $HOME/advanced-kubernetes/assignment/host-log-rotator.sh >> $HOME/log-rotator.log 2>&1
	```
	`>> $HOME/log-rotator.log 2>&1` appends everything the script prints (and its errors) to a file, because a cron job has no terminal to print to.

4. **Verify.** Check that the line is there, wait for the next minute and read the log of the rotation, then check the access log as shown in Step 0:
	```bash
	crontab -l
	tail -f ~/log-rotator.log      # Ctrl+C to stop
	```
	You should see `Rotating logs on pod/demo-...` once per minute for each pod.

5. **Stop it** before moving on: run `crontab -e` again and delete the line (or put a `#` in front of it).

> **Think about it:** this works because your cluster has a single node and your machine has `kubectl` configured. Who would install this on a real cluster? On which machine? What happens if that machine is switched off? Can you see this rotation with `kubectl get ...`?

### Part 2: Kubernetes CronJob (written by you)

A **CronJob** is a standard Kubernetes resource (no CRD needed) that starts a Job on a schedule, like `cron` on Linux, but **inside the cluster**.

The Job must enter every pod of your website and empty the access log. It needs the permission to do that, which is provided in `assignment/rbac.yaml`:
```bash
kubectl apply -f assignment/rbac.yaml -n website-operator
```

Open `assignment/log-rotator-cronjob.yaml` and complete the three `TODO`s:
1. **`schedule`**: run it every minute (same syntax as in Part 1).
2. **`labels`** of the pods created by the Job: `app: log-rotator`.
3. **Label selector** (`-l`) used by the Job to find the pods of your website. Look at the labels set by the operator with:
	```bash
	kubectl get pods --show-labels -n website-operator
	```
	A selector with several labels is written `-l key1=value1,key2=value2`. Use the labels that identify **your** website only.

Apply it and wait for the next minute:
```bash
kubectl apply -f assignment/log-rotator-cronjob.yaml -n website-operator
kubectl get cronjob,jobs,pods -n website-operator
kubectl logs -l app=log-rotator -n website-operator
```
You should see `Rotating logs on pod/...` in the logs of the Job pod, and the line count of the access log should drop (Step 0).

**Stop it** before moving on:
```bash
kubectl delete -f assignment/log-rotator-cronjob.yaml -n website-operator
kubectl delete -f assignment/rbac.yaml -n website-operator
```

### Part 3: CronJob created by the operator

Here you write neither the CronJob nor its permissions. The operator already knows how to create them: the only missing piece is a field in the CRD to ask for it.

In the `logging` section of `operator/helm-website-operator/crds/website-crd.yaml` add a second field next to `enabled`:
```yaml
                    rotateEvery:
                      type: string
```
Apply the CRD, then set a schedule in `operator/examples/website-demo.yaml` and apply it:
```yaml
  logging:
    enabled: true
    rotateEvery: "* * * * *"
```
```bash
kubectl apply -f operator/helm-website-operator/crds/website-crd.yaml
kubectl apply -f operator/examples/website-demo.yaml
kubectl get cronjob,serviceaccount,role,rolebinding -n website-operator
```
The operator created the CronJob **and** the ServiceAccount, Role and RoleBinding it needs. Wait for the next minute and check:
```bash
kubectl logs -l app=website-log-rotator -n website-operator
```
Then:
- Change `rotateEvery` to run every 2 minutes, apply the `Website` again and check that the CronJob schedule changes (`kubectl get cronjob -n website-operator`).
- Remove `rotateEvery` from the `Website` and apply it: what happens to the CronJob?

### Reflection: comparing the three approaches

Answer these questions in your report:
- **Effort:** for each part, what did *you* have to write or configure to get the rotation working?
- **Visibility:** for each part, how can someone else find out that a rotation is configured? (Hint: which ones appear in `kubectl get`?)
- **Scalability:** imagine a cluster with 10 nodes and 50 websites. What would you have to do in each case? What happens if the machine where cron runs is switched off, or if a pod moves to another node?
- **Lifecycle:** what happens to the rotation when the `Website` is deleted, in each case? And when the website is scaled to 3 replicas?
- **Which approach is the best, and which one is the most scalable? Why?**

**Take-away.** The Linux cron lives *outside* the cluster: it depends on one machine, it is invisible to Kubernetes, and it must be repeated by hand on every node or for every website. The CronJob moves the automation *inside* the cluster, where it is declarative, visible and independent of any machine, but someone still has to write it (with labels, selectors and RBAC) for every website. With the operator, the rotation becomes a **feature of the `Website` itself**: the developer of the operator writes the logic once, and every user turns it on with a single field, without knowing how CronJobs, selectors or permissions work. The operator also keeps it in sync (schedule changes, removal) and deletes it together with the website. This is the real value of an operator: operational knowledge packaged as code and offered to users through the API.

**Troubleshooting tips:**
- Part 1, `~/log-rotator.log` stays empty: cron is not running (`sudo service cron status`) or the crontab line is wrong (`crontab -l`). If it contains `kubectl: not found`, check the `PATH` line of the script.
- Part 1, `Permission denied`: the script is not executable (`chmod +x assignment/host-log-rotator.sh`).
- Part 2 / 3, the Job pod stays in `Error`: read its logs with `kubectl logs <job-pod> -n website-operator`.
- `Rotating logs` is never printed: the selector probably matches no pod (`kubectl get pods -l <your selector> -n website-operator`).
- Jobs are not created: check the `schedule` (`kubectl describe cronjob <name> -n website-operator`).

**Clean Up:**
```bash
crontab -l    # make sure the line of Part 1 is gone
kubectl delete -f assignment/traffic-generator.yaml -n website-operator
kubectl delete cronjob log-rotator --ignore-not-found -n website-operator
kubectl delete -f assignment/rbac.yaml --ignore-not-found -n website-operator
```

---

## Bonus Assignment: Telemetry


**Objective:** Deploy a custom telemetry app, ensure Prometheus scrapes its metrics, and create a Grafana dashboard for visualization and analysis.

**Prerequisites:**
- Prometheus and Grafana are installed and running as per [Module 3](#module-3-telemetry)
- You have access to your cluster via `kubectl` and Helm

**Steps:**

1. **Deploy the telemetry app using Helm in the assignment namespace:**
	 - This command installs the telemetry app using the provided Helm chart, creating the `assignment` namespace if it does not exist.
	 ```bash
	 helm install assignment-app oci://ghcr.io/unusualfor/demo-app -n assignment --create-namespace
	 ```

2. **Verify the app is running in the assignment namespace:**
	 - Check that the pod and service for the demo app are present and running.
	 ```bash
	 kubectl get pods -n assignment -l app=demo-app
	 kubectl get svc -n assignment demo-app
	 ```

3. **Test metrics endpoint:**
	 - Retrieve the ClusterIP of the demo-app service:
		 ```bash
		 CLUSTER_IP=$(kubectl get svc -n assignment demo-app -o jsonpath='{.spec.clusterIP}')
		 ```
	 - Access the metrics endpoint exposed by the app:
		 ```bash
		 curl http://$CLUSTER_IP:8000/metrics
		 ```
	 - You should see Prometheus-formatted metrics output. If not, check the pod logs and service configuration.

4. **Check Prometheus targets:**
	 - Prometheus is exposed via NodePort. Retrieve the Prometheus server URL:
		 ```bash
		 export PNODE_PORT=$(kubectl get --namespace prometheus -o jsonpath="{.spec.ports[0].nodePort}" services prometheus-server)
		 export PNODE_IP=$(kubectl get nodes -o jsonpath="{.items[0].status.addresses[0].address}")
		 echo "Prometheus UI: http://$PNODE_IP:$PNODE_PORT"
		 ```
	 - Query Prometheus targets to confirm your app appears in `activeTargets` and is `up`:
		 ```bash
		 curl http://$PNODE_IP:$PNODE_PORT/api/v1/targets | jq . | grep assignment
		 ```

		 or just access the following and filter per *assignment*:
		 
		 ```bash
		 echo "Prometheus UI - Targets: http://$PNODE_IP:$PNODE_PORT/targets"
		 ```

	 - If your app does not appear or is not `up`, check the app's service annotations and Prometheus scrape configuration.

5. **Build a dashboard in Grafana:**
	 - After confirming metrics are available, create a custom dashboard or panel in Grafana using the metrics exposed by your app (e.g., request count, latency, memory usage).
	 Check again with 
	 ```bash
	 CLUSTER_IP=$(kubectl get svc -n assignment demo-app -o jsonpath='{.spec.clusterIP}')
	 curl http://$CLUSTER_IP:8000/metrics
	 ```
	 which are the available metrics and use them appropriately (hint: some of them start with *demo_app*). 
	 
	 - Example tasks:
		 - Visualize request rate over time
		 - Show average or maximum latency
		 - Display current memory usage

	 - Use Prometheus as the data source and select your app's metrics for visualization.

	 - Make sure to create multiple panels and, for each panel itself try to relate some metrics together (e.g. how many requests were created and which was the request latency, shown in the same panel).

**Troubleshooting tips:**
- If the app pod is not running, check its logs and events:
	```bash
	kubectl logs <pod-name> -n assignment
	kubectl describe pod <pod-name> -n assignment
	```
- If metrics are not exposed, verify the app's configuration and that the `/metrics` endpoint is reachable.
- If Prometheus does not scrape the app, check service annotations and Prometheus configuration.
- If Grafana does not display metrics, verify the data source and query settings.

**Clean Up:**
To remove the assignment app and its resources:
```bash
helm uninstall assignment-app -n assignment
```

---

## Resources


### Official Documentation & Resources
- [Kubernetes Documentation](https://kubernetes.io/docs/) — Official docs for all Kubernetes concepts and APIs
- [k0s Documentation](https://docs.k0sproject.io/latest/) — Lightweight Kubernetes distribution used in this course
- [Helm Documentation](https://helm.sh/docs/) — Kubernetes package manager and chart reference
- [Prometheus Documentation](https://prometheus.io/docs/introduction/overview/) — Metrics collection and monitoring
- [Grafana Documentation](https://grafana.com/docs/) — Visualization and dashboarding platform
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