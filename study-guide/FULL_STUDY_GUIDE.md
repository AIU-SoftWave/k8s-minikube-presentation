# Kubernetes & Minikube — Complete A-to-Z Team Study Guide

> **Course:** Advanced Software Engineering — Tool Presentation & Discussion  
> **Format:** 15-Minute Team Presentation (5 Members, 15 Slides + Live Demo) + 5-Minute Discussion & Q&A  
> **Goal:** Every team member must master the **entire** topic—not just their own slides—with special mastery of **DevOps Pipeline Integration**.

---

## How to Master This Guide in 45 Minutes

| Time Block | Focus Area | Goal |
| :--- | :--- | :--- |
| **00–08 min** | Module 1: The Problem, K8s & Minikube | Explain *why* container orchestration exists without jargon. |
| **08–20 min** | Module 2: Architecture, Core Objects & Tables | Trace `kubectl apply` from CLI to running container and recite all 4 comparison tables. |
| **20–32 min** | Module 3: DevOps Pipeline Integration *(Critical)* | Walk through the full CI/CD + GitOps pipeline and explain Shift-Left with Minikube. |
| **32–40 min** | Module 4: `k8s-pulse` Annotated Demo Breakdown | Explain every single line of `configmap.yaml`, `deployment-v1/v2.yaml`, and `service.yaml`. |
| **40–45 min** | Module 5: Real-World Use Cases, Pros & Cons | Balance enthusiasm with mature engineering trade-offs (when *not* to use K8s). |

---

## Module 1: Introduction & Purpose (Slides 1–3)

### 1.1 The Problem: Why Containers Alone Are Not Enough

Docker revolutionized software packaging by bundling an application and all of its dependencies into a portable **container image**. Running 2 or 3 containers on a single laptop is easy. Running **500 containers across 20 servers** in production creates five severe operational failures:

1. **Container Sprawl:** Tracking which container runs on which host, which ports are occupied, and which version is deployed becomes unmanageable by hand.
2. **Manual Restarts & Single Points of Failure:** If a container crashes at 3:00 AM—or an entire physical/virtual server dies—someone has to detect it and restart the workload on another healthy machine.
3. **Deployment Downtime:** Stopping old containers and starting new ones manually drops live user connections and creates maintenance windows.
4. **Unpredictable Scaling Spikes:** During flash sales, exam portals, or viral traffic surges, manually provisioning servers and spinning up replicas is far too slow; scaling back down to save money is just as error-prone.
5. **Environment Drift ("Works on My Machine"):** Subtle differences between a developer's laptop, a staging server, and production cause broken deployments, misconfigured networking, and failed releases.

### 1.2 What Is Kubernetes (K8s)?

**Kubernetes** (abbreviated **K8s** — *K* + 8 letters + *s*, from the Greek word *kybernetes* meaning "helmsman" or "pilot") is an open-source **container orchestration platform** originally designed by Google (inspired by their internal **Borg** system) and donated to the **Cloud Native Computing Foundation (CNCF)** in 2014.

In one sentence:
> **Kubernetes automates the deployment, scaling, networking, load balancing, and self-healing of containerized applications across a cluster of machines.**

Instead of telling servers *step-by-step how* to run your software, you give Kubernetes a **declarative blueprint** (YAML files) describing *what* you want (e.g., "keep 4 healthy instances of `k8s-pulse:v1.0` running and reachable on port `30080`"), and Kubernetes continuously enforces that state.

### 1.3 What Is Minikube?

Running a production Kubernetes cluster requires multiple cloud VMs or servers, networking rules, cloud IAM permissions, and recurring cloud bills—far too heavy for a developer's laptop or a university classroom.

**Minikube** is an official Kubernetes SIG (Special Interest Group) tool that runs a **fully compliant, single-node Kubernetes cluster locally** on your machine (macOS, Linux, or Windows) inside a Docker container or lightweight VM.

- **Same Kubernetes API & Engine:** It runs the real `kube-apiserver`, `etcd`, `kube-scheduler`, `kube-controller-manager`, `kubelet`, and `kube-proxy`—just consolidated onto one node.
- **Same `kubectl` CLI & YAML Manifests:** The exact same manifests you apply on Minikube work on AWS EKS, Google GKE, or Azure AKS with minimal/no structural changes.
- **Zero Cloud Cost & Offline Capable:** Ideal for local development, learning, testing manifests, and CI/CD smoke tests.

---

## Module 2: Technical Understanding & Architecture (Slides 4–6)

### 2.1 Kubernetes Cluster Architecture

A Kubernetes cluster is divided into two logical planes: the **Control Plane** (the brain) and one or more **Worker Nodes** (the muscle).

```text
                        ┌───────────────────────────────────────┐
                        │           Developer / CI/CD           │
                        │        kubectl apply -f *.yaml        │
                        └───────────────────┬───────────────────┘
                                            │ HTTPS (REST / JSON)
                                            ▼
┌───────────────────────────────────────────────────────────────────────────────┐
│                         CONTROL PLANE (The Brain)                             │
│                                                                               │
│   ┌───────────────────────────┐            ┌──────────────────────────────┐   │
│   │      kube-apiserver       │◄──────────►│             etcd             │   │
│   │ (Front Door, AuthN/AuthZ, │            │ (Distributed Key-Value Store │   │
│   │  Validation, Watch API)   │            │  Single Source of Truth)     │   │
│   └─────▲───────────────▲─────┘            └──────────────────────────────┘   │
│         │               │                                                     │
│         ▼               ▼                                                     │
│   ┌──────────────┐  ┌──────────────────────────┐                              │
│   │kube-scheduler│  │ kube-controller-manager  │                              │
│   │(Picks best   │  │ (Runs reconciliation     │                              │
│   │ Worker Node) │  │  loops: ReplicaSet,      │                              │
│   └──────────────┘  │  Deployment, Node, etc.) │                              │
│                     └──────────────────────────┘                              │
└───────────────────────────────────┬───────────────────────────────────────────┘
                                    │ Control Plane ↔ Node Communication
             ┌──────────────────────┴──────────────────────┐
             ▼                                             ▼
┌─────────────────────────────────────┐   ┌─────────────────────────────────────┐
│        WORKER NODE 1 (Muscle)       │   │        WORKER NODE 2 (Muscle)       │
│  ┌───────────┐     ┌────────────┐   │   │  ┌───────────┐     ┌────────────┐   │
│  │  kubelet  │     │ kube-proxy │   │   │  │  kubelet  │     │ kube-proxy │   │
│  │(Node agent│     │(iptables / │   │   │  │(Node agent│     │(iptables / │   │
│  │& health)  │     │ IPVS rules)│   │   │  │& health)  │     │ IPVS rules)│   │
│  └─────┬─────┘     └────────────┘   │   │  └─────┬─────┘     └────────────┘   │
│        ▼                            │   │        ▼                            │
│  ┌──────────────────────────────┐   │   │  ┌──────────────────────────────┐   │
│  │ Container Runtime (containerd)│   │   │  │ Container Runtime (containerd)│   │
│  │ ┌────────────┐ ┌────────────┐│   │   │  │ ┌────────────┐ ┌────────────┐│   │
│  │ │ Pod A      │ │ Pod B      ││   │   │  │ │ Pod C      │ │ Pod D      ││   │
│  │ │ [Container]│ │ [Container]││   │   │  │ │ [Container]│ │ [Container]││   │
│  │ └────────────┘ └────────────┘│   │   │  │ └────────────┘ └────────────┘│   │
│  └──────────────────────────────┘   │   │  └──────────────────────────────┘   │
└─────────────────────────────────────┘   └─────────────────────────────────────┘
```

#### Control Plane Components
| Component | Role & Responsibility | Analogy |
| :--- | :--- | :--- |
| **`kube-apiserver`** | The sole entry point to the cluster. Exposes the Kubernetes REST API, handles authentication, authorization (RBAC), schema validation, and serves as the communication hub for all other components. Nothing talks directly to `etcd` except the API Server. | Air Traffic Control Tower |
| **`etcd`** | Consistent, highly available distributed key-value store (using the Raft consensus algorithm) that persists **all** cluster state, configurations, desired state, and secrets. | Cluster's Black Box / Database |
| **`kube-scheduler`** | Watches for newly created Pods with no assigned node, evaluates CPU/RAM requests, affinity rules, taints/tolerations, and selects the optimal Worker Node. | Logistics Dispatcher |
| **`kube-controller-manager`** | Runs background control loops (Node Controller, ReplicaSet Controller, Deployment Controller, Endpoints Controller) that continuously compare **Actual State** against **Desired State** and issue corrections. | Autopilot System |
| *(Optional)* **`cloud-controller-manager`** | Integrates with cloud provider APIs (AWS, GCP, Azure) to provision external LoadBalancers, cloud volumes, and node lifecycle hooks. *(Not needed in local Minikube.)* | Cloud Adapter |

#### Worker Node Components
| Component | Role & Responsibility |
| :--- | :--- |
| **`kubelet`** | Primary node agent running on every worker node. Receives PodSpecs from `kube-apiserver`, instructs the Container Runtime to start/stop containers, runs Liveness/Readiness probes, and reports Pod & Node health back to the Control Plane. |
| **`kube-proxy`** | Network proxy on each node that maintains OS-level network rules (`iptables` or `IPVS`) so traffic hitting a Kubernetes **Service** virtual IP (or NodePort) is load-balanced to healthy backend Pods. |
| **Container Runtime** | Software that actually pulls images and runs containers via the **Container Runtime Interface (CRI)**—most commonly **`containerd`** or **`CRI-O`** (Kubernetes deprecated the `dockershim` bridge in v1.24, though Docker-built OCI images remain 100% compatible). |

---

### 2.2 Core Kubernetes Objects

1. **Pod:** The **smallest deployable unit** in Kubernetes. A Pod wraps one (most common) or more tightly coupled containers (e.g., main app + logging sidecar) that share the same **network namespace** (same Pod IP, communicate over `localhost`) and **storage volumes**. Pods are **ephemeral** (mortal)—if a Pod dies, it is never resurrected; a brand-new Pod with a new IP replaces it.
2. **ReplicaSet:** Ensures a specified number of identical Pod replicas are running at all times. If a Pod crashes or is deleted, the ReplicaSet Controller creates a replacement immediately. *(In practice, you rarely write raw ReplicaSet YAML; you let a Deployment manage it.)*
3. **Deployment:** Higher-level abstraction that manages ReplicaSets to provide **declarative updates**, **zero-downtime rolling updates**, and **instant rollbacks** (`kubectl rollout undo`). When you update an image from `v1.0` to `v2.0`, the Deployment creates a new ReplicaSet for `v2.0`, gradually scales it up while scaling the `v1.0` ReplicaSet down, and preserves the old ReplicaSet for rollback.
4. **Service:** Because Pods are ephemeral and change IP addresses every time they restart or scale, a **Service** provides a **stable virtual IP, stable DNS name** (e.g., `k8s-pulse-svc.default.svc.cluster.local`), and **built-in Layer-4 load balancing** across all healthy Pods matching its `selector` labels (e.g., `app: k8s-pulse`).
5. **ConfigMap & Secret:** Decouple configuration from container images so the same image runs identically in Dev, Staging, and Production:
   - **ConfigMap:** Stores non-sensitive key-value configuration (UI theme, feature flags, log level, API URLs) injected as environment variables or mounted files.
   - **Secret:** Stores sensitive data (DB passwords, API tokens, TLS certificates) encoded in Base64 (and encrypted at rest in `etcd` when configured, protected via RBAC).
6. **Namespace:** Virtual cluster boundary inside a physical cluster used to isolate environments (`dev`, `staging`, `prod`), teams, and resource quotas.

---

### 2.3 The Declarative Reconciliation Loop

This is the single most important architectural pattern in Kubernetes:

```text
         ┌───────────────────────────────────────────────┐
         │   1. OBSERVE Actual State (via kube-apiserver │
         │      Watch API & kubelet status reports)      │
         └───────────────────────┬───────────────────────┘
                                 ▼
         ┌───────────────────────────────────────────────┐
         │   2. DIFF Actual State vs. Desired State      │
         │      stored in etcd (e.g., 3 running vs. 4)   │
         └───────────────────────┬───────────────────────┘
                                 ▼
         ┌───────────────────────────────────────────────┐
         │   3. ACT to Converge State (e.g., schedule    │
         │      1 new Pod so Actual == Desired == 4)     │
         └───────────────────────┬───────────────────────┘
                                 │
                                 └──────────► Repeats continuously (forever)
```

Because controllers run this loop continuously:
- **Self-healing** isn't a special script—it's just the ReplicaSet controller noticing `actual (3) != desired (4)` and acting.
- **Scaling** is simply updating `desired` from `2` to `4` in `etcd`.
- **Rolling updates** are the Deployment controller converging two ReplicaSets toward the new Pod template spec.

---

### 2.4 Essential Comparison Tables

#### Table A: Docker vs. Docker Compose vs. Kubernetes vs. Minikube
| Dimension | Docker | Docker Compose | Kubernetes (K8s) | Minikube |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Purpose** | Build, package & run individual containers | Define & run multi-container apps on a **single host** | Production-grade multi-node container orchestration | Local single-node Kubernetes cluster for dev/test |
| **Scale** | 1 container at a time | 1 machine (local/small host) | Tens to thousands of nodes | 1 node (laptop/workstation) |
| **Self-Healing** | Basic `--restart=always` on same host | Basic container restart on same host | Full cluster-wide rescheduling, health probes, node failover | Full K8s self-healing on single local node |
| **Zero-Downtime Rollouts** | Manual | Not native | Built-in RollingUpdate, Canary, Blue/Green, Rollback | Identical to full K8s |
| **Production Ready?** | Runtime/image builder (yes) | Small single-host setups only | **Yes** — industry standard | **No** — local dev, learning & CI testing only |

#### Table B: Kubernetes Service Types & Ingress
| Type | Scope / Access | Port Range / Mechanism | Typical Use Case |
| :--- | :--- | :--- | :--- |
| **`ClusterIP`** *(Default)* | Internal to the cluster only | Virtual cluster IP + targetPort | Internal microservice-to-microservice calls (e.g., backend to database) |
| **`NodePort`** | External via `<NodeIP>:<NodePort>` | Opens static port `30000–32767` on every node | **Local Minikube demos (our `k8s-pulse-svc` on `30080`)**, quick debugging |
| **`LoadBalancer`** | External via cloud provider LB | Provisions AWS ELB/NLB, GCP LB, Azure LB | Exposing production services directly in managed cloud K8s |
| **`Ingress`** *(L7 Router)* | External HTTP/HTTPS by host & path | Single IP routing `/api` -> svc-a, `/web` -> svc-b + TLS termination | Production web apps with custom domains, SSL/TLS, path-based routing |

#### Table C: Imperative vs. Declarative Management
| Aspect | Imperative (`kubectl run`, `kubectl scale`) | Declarative (`kubectl apply -f manifest.yaml`) |
| :--- | :--- | :--- |
| **Philosophy** | Tell Kubernetes **how** to make a change step-by-step | Tell Kubernetes **what** final state you want in YAML |
| **Version Control (Git)** | Hard to audit; lives in terminal history | Stored in Git with PR reviews, diffs, and rollback history |
| **Idempotency** | Running twice often fails (`already exists`) | Safe to run 100 times — converges to exact YAML state |
| **Best Use** | Live demos, quick debugging, emergencies | **Production CI/CD & GitOps (Industry Best Practice)** |

#### Table D: Workload Controllers — Deployment vs. StatefulSet vs. DaemonSet
| Controller | Pod Identity | Storage & Network | Typical Use Case |
| :--- | :--- | :--- | :--- |
| **`Deployment`** | Stateless, interchangeable, random hashes (`k8s-pulse-7f9b...`) | Ephemeral or shared RWX volume | Web apps, REST APIs, microservices (**our `k8s-pulse` demo**) |
| **`StatefulSet`** | Ordered, sticky identities (`db-0`, `db-1`, `db-2`) | Dedicated PersistentVolumeClaim per Pod + stable DNS | Databases (PostgreSQL, MongoDB), Kafka, Redis clusters |
| **`DaemonSet`** | Exactly **one Pod per Node** (or matching subset) | Node-level host access | Log collectors (Fluentd), monitoring agents (Prometheus Node Exporter), CNI plugins |

---

### 2.5 How Minikube Works Under the Hood

When you run `minikube start --driver=docker`:
1. Minikube launches a single privileged Docker container (or lightweight VM via VirtualBox/Hyper-V/QEMU) running a Linux environment pre-packaged with **all Control Plane components + Worker Node components (`kubelet`, `kube-proxy`, `containerd`)** on one node named `minikube`.
2. It automatically configures `~/.kube/config` so your local **`kubectl`** points straight to the Minikube `kube-apiserver`.
3. **Built-in Image Sharing (`eval $(minikube docker-env)`):** Points your terminal's Docker CLI at Minikube's internal Docker daemon so locally built images (`k8s-pulse:1.0`, `k8s-pulse:2.0`) are immediately available inside the cluster without pushing to Docker Hub (which is why our manifests use `imagePullPolicy: Never`).
4. **Rich Addon Ecosystem (`minikube addons enable <name>`):**
   - `dashboard`: Official Kubernetes Web UI for inspecting Pods, Deployments, logs, and resource graphs.
   - `ingress`: Installs the NGINX Ingress Controller locally to test domain/path routing before cloud deployment.
   - `metrics-server`: Collects CPU/RAM metrics required for `kubectl top pods` and testing Horizontal Pod Autoscalers (HPA).

---

## Module 3: DevOps Pipeline Integration — CRITICAL SECTION (Slides 7–9)

> **Exam & Q&A Priority #1:** Every member of the team MUST be able to explain this section fluently. Instructors almost always grade tool presentations heavily on *how the tool integrates into the end-to-end Software Engineering / DevOps lifecycle*.

### 3.1 Mapping Kubernetes & Minikube onto the DevOps Lifecycle

The 8 classic stages of the DevOps infinity loop are: **Plan → Code → Build → Test → Release → Deploy → Operate → Monitor**.

| DevOps Stage | Role of **Minikube** | Role of **Kubernetes (Production/Staging)** | Companion Tools |
| :--- | :--- | :--- | :--- |
| **1. Plan** | — | — | Jira, GitHub Issues |
| **2. Code** | **PRIMARY FIT (Shift-Left):** Developers test app + K8s YAML manifests locally against a real K8s API. | — | VS Code, Git, GitHub |
| **3. Build** | Build & test Docker images locally inside Minikube's daemon. | — | Docker, BuildKit, Maven/npm |
| **4. Test** | **PRIMARY FIT:** Run integration tests, smoke tests, probe tests, and Ingress rules locally or in CI runners before pushing to Staging. | Ephemeral PR preview namespaces in Staging K8s. | Pytest/Jest, Trivy, Minikube/Kind |
| **5. Release** | Validate Helm charts & YAML manifests (`kubectl apply --dry-run`). | Immutable versioned container images + Helm charts / GitOps manifests tagged for release. | Docker Hub, GHCR, Helm, Kustomize |
| **6. Deploy** | Local dry-run of rolling updates & rollbacks. | **PRIMARY FIT:** Executes declarative zero-downtime rollouts (RollingUpdate, Canary, Blue/Green). | GitHub Actions, Jenkins, **ArgoCD / Flux** |
| **7. Operate** | — | **PRIMARY FIT:** Self-healing, Horizontal Pod Autoscaling (HPA), service discovery, secret rotation, RBAC. | Kubernetes Control Plane |
| **8. Monitor** | Test `/metrics` & `/healthz` endpoints with `metrics-server`. | Exposes pod/node telemetry to observability stack; triggers alerts & auto-scaling. | Prometheus, Grafana, OpenTelemetry, Loki |

**Key Takeaway to Memorize:**
- **Kubernetes** owns **Deploy & Operate** (the right side of the DevOps loop).
- **Minikube** brings Kubernetes left into **Code, Build & Local Test** (**Shift-Left Testing**), eliminating "works in Docker on my laptop, breaks in Kubernetes in production."

---

### 3.2 End-to-End CI/CD + GitOps Architecture Diagram

```text
  [SHIFT-LEFT: LOCAL DEV]
  Developer Laptop ──► Code + Dockerfile + K8s YAML ──► Tested on MINIKUBE
                                   │
                                   │ git push / Pull Request
                                   ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                     CONTINUOUS INTEGRATION (CI)                              │
│                                                                              │
│  ┌──────────────┐   ┌────────────────────────────────────┐   ┌────────────┐  │
│  │  Git / GitHub│──►│    GitHub Actions / Jenkins        │──►│ Container  │  │
│  │  (App Repo)  │   │ 1. Lint & Unit Tests               │   │ Registry   │  │
│  └──────────────┘   │ 2. Vulnerability Scan (Trivy)      │   │(Docker Hub │  │
│                     │ 3. docker build (immutable tag:    │   │  or GHCR)  │  │
│                     │    k8s-pulse:sha-a1b2c3 / v2.0)    │   └─────┬──────┘  │
│                     │ 4. docker push                     │         │         │
│                     └────────────────┬───────────────────┘         │         │
└──────────────────────────────────────┼─────────────────────────────┼─────────┘
                                       │ Update image tag in         │ Pulls
                                       │ GitOps / Helm Repo          │ Image
                                       ▼                             │
┌────────────────────────────────────────────────────────────────────┼─────────┐
│                     CONTINUOUS DEPLOYMENT (CD — GitOps)            │         │
│                                                                    │         │
│  ┌──────────────────────┐     Pull & Sync     ┌────────────────────▼──────┐  │
│  │  Helm Charts /       │◄───────────────────►│  ArgoCD / Flux Controller │  │
│  │  GitOps Config Repo  │   (Reconciles Git   │  (Runs inside K8s)        │  │
│  │  (Desired State)     │    with Cluster)    └────────────┬──────────────┘  │
│  └──────────────────────┘                                  │                 │
│                                                            ▼                 │
│                                               ┌───────────────────────────┐  │
│                                               │    KUBERNETES CLUSTER     │  │
│                                               │  (Staging -> Production)  │  │
│                                               │  • Rolling Update (0 down)│  │
│                                               │  • Self-Healing & HPA     │  │
│                                               │  • Instant Rollback       │  │
│                                               └────────────┬──────────────┘  │
└────────────────────────────────────────────────────────────┼─────────────────┘
                                                             │ Scrapes /metrics
                                                             ▼
                                                ┌───────────────────────────┐
                                                │     OBSERVABILITY         │
                                                │  Prometheus + Grafana     │
                                                │  (Metrics, Logs, Alerts)  │
                                                └───────────────────────────┘
```

### 3.3 Push-Based CD vs. Pull-Based GitOps

| Dimension | Push-Based CD (e.g., GitHub Actions running `kubectl apply`) | Pull-Based GitOps (e.g., ArgoCD / Flux inside K8s) |
| :--- | :--- | :--- |
| **How Deployment Happens** | External CI pipeline holds cluster credentials and *pushes* manifests into `kube-apiserver`. | An operator *inside* Kubernetes watches a Git repo and *pulls* changes whenever Git diverges from cluster state. |
| **Security Posture** | CI system needs powerful cluster admin kubeconfig secrets (wider blast radius). | Cluster credentials never leave the cluster; Git commits/PRs act as the audit gate. |
| **Drift Detection** | None by default—if someone manually edits a live Pod/Deployment, CI doesn't know. | **Automatic drift correction**—ArgoCD detects manual changes and reverts them back to Git's truth. |
| **When Used** | Small teams, simple pipelines, fast prototypes. | Modern enterprise production Kubernetes deployments. |

### 3.4 Where Companion DevOps Tools Fit (Don't Confuse Them!)

- **Docker:** *Builds* the container image (packaging artifact). Kubernetes *runs and orchestrates* it.
- **Terraform (IaC for Infrastructure):** Provisions the underlying cloud infrastructure *beneath* Kubernetes (VPCs, subnets, IAM roles, the AWS EKS/GCP GKE cluster itself).
- **Helm / Kustomize (Kubernetes Packaging):** Templates and packages Kubernetes YAML manifests so you don't copy-paste YAML across Dev, Staging, and Production (e.g., changing replica count or image tag via `values.yaml`).
- **ArgoCD / Flux (GitOps CD):** Syncs rendered manifests/Helm charts from Git into the Kubernetes cluster continuously.
- **Prometheus & Grafana (Observability):** Scrapes metrics from Pods/Nodes and visualizes latency, CPU/memory, error rates, and alerts.

### 3.5 Why Kubernetes Is Uniquely Suited for This Stage

1. **Declarative Infrastructure as Code (IaC):** Your entire deployment topology (replicas, ports, probes, config, scaling limits) is plain text YAML reviewed in Git Pull Requests.
2. **GitOps Alignment:** Because Kubernetes already runs a declarative reconciliation loop natively, pairing it with GitOps (ArgoCD) makes Git the single source of truth from code to running cluster.
3. **Zero-Downtime Rollouts & Instant Rollbacks:** Readiness probes + `maxUnavailable: 0` guarantee traffic never hits an unready container, and `kubectl rollout undo` reverts a bad release in seconds.
4. **True Environment Parity:** **Minikube (Laptop) → Staging Cluster → Production Cluster** all speak the identical Kubernetes API and execute the exact same manifests—drastically reducing release failures.

---

## Module 4: Annotated Breakdown of Our Live Demo (`k8s-pulse`) (Slides 10–11)

### 4.1 What Is `k8s-pulse`?

`k8s-pulse` is our custom lightweight microservice built specifically to make invisible Kubernetes concepts **visually obvious in real time**:
- **`v1.0` (K8s Blue theme):** Displays the version badge (`v1.0`), the exact **Pod Hostname** serving the request (so refreshing/polling proves `k8s-pulse-svc` load-balances traffic across multiple Pods), Pod IP, uptime, and values injected from our `ConfigMap`.
- **`v2.0` (Emerald Green theme):** Identical architecture with an updated visual theme and version banner so the audience can **watch a zero-downtime rolling update happen live** as responses shift smoothly from Blue (`v1.0`) to Emerald (`v2.0`)—and revert cleanly back to Blue on rollback.

### 4.2 Annotated YAML Manifests

#### 1. `configmap.yaml` — Externalizing Configuration
```yaml
apiVersion: v1                    # Core Kubernetes API group
kind: ConfigMap                   # Object type: non-sensitive key-value config
metadata:
  name: k8s-pulse-config          # Referenced by Deployment pods via envFrom/configMapRef
  labels:
    app: k8s-pulse
data:
  APP_ENV: "minikube-demo"        # Injected into container environment variables
  APP_GREETING: "Live on Kubernetes (Minikube)!"
  LOG_LEVEL: "info"
```
> **Why this matters:** Changing `APP_GREETING` or `APP_ENV` does **not** require rebuilding the Docker image. That's the 12-Factor App principle of separating config from code.

#### 2. `deployment-v1.yaml` — Declarative Workload, Probes & Zero-Downtime Strategy
```yaml
apiVersion: apps/v1               # Apps API group (Deployments, ReplicaSets, StatefulSets)
kind: Deployment
metadata:
  name: k8s-pulse                 # Deployment name (shared across v1 and v2 for rolling updates!)
  labels:
    app: k8s-pulse
spec:
  replicas: 2                     # Desired state: 2 identical Pods running at all times
  revisionHistoryLimit: 5         # Keeps up to 5 old ReplicaSets so `rollout undo` works
  strategy:
    type: RollingUpdate           # Replace Pods incrementally instead of Recreate (downtime)
    rollingUpdate:
      maxSurge: 1                 # Allow 1 extra Pod above desired count during rollout
      maxUnavailable: 0           # NEVER drop below desired healthy Pods -> ZERO DOWNTIME
  selector:
    matchLabels:
      app: k8s-pulse              # Must match template.metadata.labels below
  template:                       # Pod blueprint used by the ReplicaSet
    metadata:
      labels:
        app: k8s-pulse            # Links Pods to both Deployment AND Service selector
        version: "v1.0"
    spec:
      containers:
        - name: k8s-pulse
          image: k8s-pulse:1.0    # Local image built inside Minikube's Docker daemon
          imagePullPolicy: Never  # CRITICAL FOR DEMO: Never try pulling from Docker Hub!
          ports:
            - containerPort: 8080 # Port the app listens on inside the container
          envFrom:
            - configMapRef:
                name: k8s-pulse-config  # Injects all keys from configmap.yaml as env vars
          resources:
            requests:             # Guaranteed minimum used by kube-scheduler for placement
              cpu: "50m"
              memory: "64Mi"
            limits:               # Hard ceiling to prevent noisy-neighbor OOM crashes
              cpu: "200m"
              memory: "128Mi"
          readinessProbe:         # Controls TRAFFIC: Pod gets Service traffic ONLY when passing
            httpGet:
              path: /ready        # (or /healthz)
              port: 8080
            initialDelaySeconds: 2
            periodSeconds: 3
          livenessProbe:          # Controls RESTARTS: kubelet restarts container if this fails
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 5
            periodSeconds: 5
```

#### 3. `deployment-v2.yaml` — Triggering the Rolling Update
Identical `metadata.name: k8s-pulse` and `selector.matchLabels`—only the Pod template changes:
```yaml
    metadata:
      labels:
        app: k8s-pulse
        version: "v2.0"           # Updated version label
    spec:
      containers:
        - name: k8s-pulse
          image: k8s-pulse:2.0    # Emerald v2.0 image -> triggers new ReplicaSet creation!
          imagePullPolicy: Never
```
> **Why `metadata.name` stays `k8s-pulse`:** Because the Deployment name is the same, `kubectl apply -f deployment-v2.yaml` updates the existing Deployment in-place, creating a new ReplicaSet (`v2.0`) while gracefully terminating the old ReplicaSet (`v1.0`) one Pod at a time—respecting `maxUnavailable: 0` and `readinessProbe`.

#### 4. `service.yaml` — Stable Networking & Load Balancing
```yaml
apiVersion: v1
kind: Service
metadata:
  name: k8s-pulse-svc             # Stable DNS name inside cluster
spec:
  type: NodePort                  # Exposes service externally on Minikube's Node IP
  selector:
    app: k8s-pulse                # Dynamically discovers ALL Ready Pods with app=k8s-pulse
  ports:
    - protocol: TCP
      port: 80                    # Internal ClusterIP port
      targetPort: 8080            # Container port inside the Pod
      nodePort: 30080             # Static external port (must be between 30000-32767)
```

### 4.3 What Happens Under the Hood During Each Live Demo Step

| Demo Step | Command Executed | What Kubernetes Does Internally |
| :--- | :--- | :--- |
| **1. Cluster Check** | `minikube status` & `kubectl get nodes` | Confirms Control Plane, `kubelet`, and `kube-apiserver` are `Ready` on the local `minikube` node. |
| **2. Deploy v1.0** | `kubectl apply -f configmap.yaml -f deployment-v1.yaml -f service.yaml` | `kube-apiserver` validates & writes desired state to `etcd` → Deployment Controller creates a ReplicaSet → ReplicaSet Controller creates 2 Pods → `kube-scheduler` assigns them to `minikube` → `kubelet` starts `k8s-pulse:1.0` via `containerd` → once `readinessProbe` passes, `kube-proxy` adds both Pod IPs to `k8s-pulse-svc` Endpoints. |
| **3. Live Traffic & Load Balancing** | `minikube service k8s-pulse-svc --url` (or `http://<minikube-ip>:30080`) | Every HTTP request hits `NodePort 30080` → `kube-proxy` (`iptables`/`IPVS`) distributes requests across the healthy Pod IPs → UI shows alternating Pod hostnames in **K8s Blue (`v1.0`)**. |
| **4. Scale to 4 Replicas** | `kubectl scale deployment k8s-pulse --replicas=4` | Updates `spec.replicas` to `4` in `etcd` → ReplicaSet Controller sees `actual (2) < desired (4)` → spins up 2 new Pods → Service automatically routes traffic across all 4 Pods with zero config changes. |
| **5. Self-Healing** | `kubectl delete pod <pod-name>` | Terminates one Pod → Endpoints Controller immediately removes it from `k8s-pulse-svc` → ReplicaSet Controller detects `actual (3) != desired (4)` within milliseconds → launches a brand-new replacement Pod automatically. |
| **6. Rolling Update (`v2.0`) & Rollback (`v1.0`)** | `kubectl apply -f deployment-v2.yaml` → `kubectl rollout status deployment/k8s-pulse` → `kubectl rollout undo deployment/k8s-pulse` | Deployment creates a `v2.0` ReplicaSet, starts 1 Emerald Pod (`maxSurge: 1`), waits for `readinessProbe` to pass, then terminates 1 Blue Pod (`maxUnavailable: 0`)—repeating until all 4 are Emerald with zero failed requests. On `rollout undo`, Deployment swaps back to the cached `v1.0` ReplicaSet revision in seconds. |

---

## Module 5: Real-World Applications, Advantages & Limitations (Slides 12–15)

### 5.1 Real-World Applications

1. **Microservices at Global Scale:**
   - **E-Commerce (e.g., Shopify, Adidas, Walmart):** Independent checkout, inventory, and recommendation services scale horizontally during Black Friday surges and scale back down automatically afterward.
   - **Streaming & Media (e.g., Spotify, HBO, OpenAI/AI platforms):** Hundreds of microservices deployed thousands of times per day using automated canary rollouts and self-healing clusters.
   - **FinTech & Banking (e.g., Capital One, Monzo):** Strong namespace/RBAC isolation, auditable GitOps pipelines, and high-availability multi-zone deployments.
2. **Multi-Cloud & Hybrid-Cloud Portability:**
   - Because Kubernetes provides a standardized abstraction layer, teams deploy the **same manifests** on **AWS EKS**, **Google GKE**, **Azure AKS**, or on-premise bare metal—preventing cloud vendor lock-in.
3. **Ephemeral CI/CD Environments & Local Parity:**
   - Organizations spin up temporary per-Pull-Request preview namespaces in Kubernetes for QA review, while developers run **Minikube** locally to catch manifest and networking bugs *before* opening a PR.

### 5.2 Key Advantages

| Advantage | Engineering Impact |
| :--- | :--- |
| **Self-Healing & High Availability** | Automatic container restarts, Pod rescheduling on node failure, and automated traffic removal from unhealthy Pods. |
| **Elastic Horizontal Scaling** | Manual (`kubectl scale`) or automatic via **HPA** (CPU/memory/custom metrics) and **Cluster Autoscaler** (nodes). |
| **Zero-Downtime Releases & Rollbacks** | Rolling updates, Blue/Green, and Canary strategies eliminate maintenance windows and slash Mean Time to Recovery (MTTR). |
| **Declarative IaC & GitOps Ready** | Reproducible, version-controlled infrastructure with drift prevention. |
| **Cloud Portability** | Write once, run across Minikube, AWS EKS, GCP GKE, Azure AKS, or private data centers. |
| **Resource Efficiency (Bin-Packing)** | `kube-scheduler` packs containers densely onto nodes based on `requests`/`limits`, lowering cloud compute bills. |

### 5.3 Limitations & Engineering Trade-Offs

A strong Advanced Software Engineering presentation is **honest and balanced**—never pitch Kubernetes as a silver bullet.

#### Kubernetes Limitations
1. **Steep Learning Curve:** Dozens of abstractions (Pods, Services, Ingress, CNI, CSI, RBAC, NetworkPolicies, CRDs) require significant team ramp-up time.
2. **YAML & Configuration Sprawl:** Managing raw YAML across dozens of microservices and environments becomes painful quickly without tooling like **Helm** or **Kustomize**.
3. **Stateful Workloads Are Harder:** Running production databases inside Kubernetes requires StatefulSets, PersistentVolumes, StorageClasses, backup operators, and careful disaster recovery—many teams still prefer managed cloud databases (e.g., AWS RDS) alongside stateless K8s apps.
4. **Overkill for Small Apps / MVPs:** For a 1–3 service startup app or simple monolith, Kubernetes adds unnecessary operational overhead compared to PaaS options (Render, Fly.io, AWS App Runner, Cloud Run) or Docker Compose.
5. **Security & Cluster Operations Complexity:** Securing `etcd`, configuring RBAC least-privilege, network policies, upgrades, and patching requires dedicated platform/DevOps expertise (mitigated partially by managed services like EKS/GKE/AKS).

#### Minikube Limitations
1. **Single-Node Architecture:** Cannot authentically simulate multi-node failure scenarios, cross-node network latency, or distributed node affinity at scale.
2. **Never for Production:** Lacks high-availability Control Plane (`etcd` quorum), production TLS/IAM integration, and enterprise SLAs.
3. **Heavy Local Resource Footprint:** Consumes noticeable laptop RAM (typically 2–4 GB+) and CPU, especially when running addons (`ingress`, `metrics-server`, `dashboard`).
4. **Cloud Feature Gaps:** `LoadBalancer` services require `minikube tunnel` workarounds, and cloud-specific storage/IAM integrations behave differently than in AWS/GCP/Azure.

---

## Module 6: 30-Minute Team Rehearsal Plan

Run this exact 30-minute rehearsal together at least **24 hours before presentation day** (and once more the morning of):

| Minute | Activity | Success Criteria |
| :--- | :--- | :--- |
| **00–03 min** | **Pre-Flight Tech Check (Member 4)** | Verify `minikube status` is `Running`, `k8s-pulse:1.0` & `k8s-pulse:2.0` images exist in Minikube (`minikube image ls`), font size in terminal is 18pt+, browser tab is clean, and backup screen-recording video is ready in case of Wi-Fi/projector glitch. |
| **03–18 min** | **Full Timed Dry Run (15:00 Sharp)** | Use a visible stopwatch. Strict checkpoints: M1 ends at `2:30`, M2 ends at `5:30`, M3 ends at `8:30`, M4 ends at `12:30`, M5 ends at `15:00`. Practice exact handoff lines—no awkward pauses! |
| **18–22 min** | **Timing Calibration & Cuts** | If anyone went >15 seconds over, trim filler words—never cut Member 3's DevOps integration or Member 4's rolling update. |
| **22–28 min** | **Rapid-Fire Q&A Drill (All 5 Members)** | Pick 10 questions from `QA_PREP_BANK.md` (at least 5 from Category 1: DevOps Pipeline Integration). Rule: **answer in 20 seconds max**, and assign questions to *non-owners* (e.g., ask Member 1 a DevOps question, ask Member 5 a Demo question) to prove full-team mastery. |
| **28–30 min** | **Emergency Failover Check** | Confirm: if Member 4's laptop freezes during the live demo, Member 4 smoothly switches to the pre-recorded demo / screenshots while still narrating every Kubernetes mechanism without panicking. |
