# Kubernetes & Minikube — 1-Page Presentation & Q&A Cheat Sheet

> **Presentation Split (15:00 Sharp):** M1 Intro `2:30` (S1–3) → M2 Tech `3:00` (S4–6) → M3 DevOps `3:00` (S7–9) → M4 Live Demo `4:00` (S10–11) → M5 Real-World/Pros/Cons `2:30` (S12–15) → **Q&A `5:00`**

---

## 1. Core `minikube` & `kubectl` Commands

| Command | Purpose / What It Does |
| :--- | :--- |
| `minikube start --driver=docker` | Starts a local single-node K8s cluster inside Docker |
| `minikube status` | Checks Control Plane, `kubelet`, and `kube-apiserver` status |
| `eval $(minikube docker-env)` | Points local Docker CLI to Minikube's internal image daemon |
| `minikube addons enable <name>` | Enables `dashboard`, `ingress`, or `metrics-server` |
| `minikube service k8s-pulse-svc --url` | Prints/opens the accessible local URL for our NodePort Service |
| `kubectl get nodes` / `kubectl get pods,svc` | Lists cluster nodes, Pods, and Services with live status |
| `kubectl apply -f <file.yaml>` | **Declaratively** creates or updates resources to match YAML |
| `kubectl scale deployment k8s-pulse --replicas=4` | Scales desired Pod replicas horizontally to 4 |
| `kubectl delete pod <pod-name>` | Deletes a Pod (triggers instant **self-healing** via ReplicaSet) |
| `kubectl rollout status deployment/k8s-pulse` | Watches live zero-downtime RollingUpdate progress |
| `kubectl rollout undo deployment/k8s-pulse` | Instant **rollback** to previous cached ReplicaSet revision |
| `kubectl describe pod <name>` / `kubectl logs <name>` | Inspects Pod events/errors & container stdout logs |

---

## 2. Core Kubernetes Objects & Architecture (1-Line Definitions)

- **Control Plane (The Brain):**
  - **`kube-apiserver`:** Front door REST API (AuthN, RBAC, validation); hub for all components.
  - **`etcd`:** Distributed Raft key-value store; cluster's **single source of truth**.
  - **`kube-scheduler`:** Picks the optimal Worker Node for newly created Pods (CPU/RAM/rules).
  - **`kube-controller-manager`:** Runs continuous **Reconciliation Loops** (`Observe → Diff → Act`).
- **Worker Nodes (The Muscle):**
  - **`kubelet`:** Node agent managing container lifecycle and executing health probes.
  - **`kube-proxy`:** Maintains `iptables`/`IPVS` rules for Service load balancing.
  - **Container Runtime (`containerd`):** Pulls OCI images and runs containers via CRI.
- **Core Objects:**
  - **Pod:** Smallest deployable unit (1+ containers sharing IP & volumes); **ephemeral**.
  - **ReplicaSet:** Guarantees $N$ identical Pods are always running (self-healing).
  - **Deployment:** Manages ReplicaSets for **zero-downtime rolling updates** & **rollbacks**.
  - **Service:** Stable virtual IP, CoreDNS name, and L4 load balancer over dynamic Pod IPs.
  - **ConfigMap / Secret:** Inject non-sensitive config / sensitive credentials at runtime (decoupled from image).
  - **StatefulSet / DaemonSet:** Ordered sticky Pods + persistent disks (DBs) / 1 Pod per Node (agents).

---

## 3. DevOps Pipeline Stage Mapping *(Q&A Priority #1)*

```text
[Code / Build / Local Test]  ──►  [CI: Test + Docker Build]  ──►  [Registry]  ──►  [CD / GitOps]  ──►  [Deploy & Operate]  ──►  [Monitor]
    MINIKUBE (Shift-Left)         GitHub Actions / Jenkins        Docker Hub/GHCR   Helm + ArgoCD       KUBERNETES CLUSTER    Prometheus + Grafana
```

- **Minikube = Code, Build & Local Test (Shift-Left):** Catches broken YAML, probes, and networking locally before CI.
- **Kubernetes = Deploy & Operate:** Declarative IaC, GitOps drift prevention, zero-downtime rollouts, HPA, self-healing.
- **Tool Boundaries (Never Confuse!):** **Docker** builds images | **Terraform** builds cloud infra/clusters | **Helm** templates K8s YAML | **ArgoCD** pulls & syncs Git → K8s (Pull GitOps) | **Kubernetes** orchestrates containers.
- **Environment Parity:** Identical Kubernetes API & manifests from **Minikube (Laptop) → Staging → Production (EKS/GKE/AKS)**.

---

## 4. Key Numbers, Parameters & Facts to Remember

| Category | Must-Know Facts |
| :--- | :--- |
| **Our Demo App (`k8s-pulse`)** | `v1.0` (**K8s Blue**) → `v2.0` (**Emerald**); manifests: `configmap.yaml`, `deployment-v1.yaml`, `deployment-v2.yaml`, `service.yaml` |
| **Demo Service & Port** | `k8s-pulse-svc` — `type: NodePort`, port `30080` *(valid NodePort range: **`30000–32767`**)* |
| **Why `imagePullPolicy: Never`** | Forces `kubelet` to use images built locally inside Minikube (avoids Docker Hub `ImagePullBackOff`) |
| **Rolling Update Params** | `maxUnavailable: 0` (100% capacity, **zero downtime**) + `maxSurge: 1` (1 extra Pod during rollout); default K8s is `25% / 25%` |
| **Health Probes (3 Types)** | **Readiness** (controls *Service traffic*), **Liveness** (triggers *container restart*), **Startup** (waits for slow boot) |
| **Service Types (4)** | `ClusterIP` (internal default) · `NodePort` (`30000–32767`) · `LoadBalancer` (cloud LB) · `Ingress` (L7 HTTP/HTTPS host/path + TLS) |
| **Managed Cloud K8s** | **AWS EKS** · **Google GKE** · **Azure AKS** (cloud runs Control Plane; portable YAML avoids vendor lock-in) |
| **Secrets Security Fact** | Default K8s Secrets are only **Base64-encoded** (NOT encrypted)—prod uses `etcd` encryption + RBAC + Vault/ESO |
| **When NOT to Use K8s** | Small team (<5–10 devs), simple monolith / 1–3 services, early MVP → use Docker Compose or PaaS (Cloud Run / App Runner) |
| **Minikube Hard Limits** | Single-node only · Heavy laptop RAM/CPU (2–4 GB+) · **NEVER for production** (no HA `etcd` quorum or SLA) |
