# Kubernetes & Minikube — 40-Question Q&A Preparation Bank

> **Format:** 5-Minute Live Q&A after the presentation.  
> **Golden Rule for Q&A:** Deliver the **20-Second Presentation Answer** first—direct, crisp, zero rambling. Only unpack the **Deep Technical Follow-Up** if the instructor asks *"Can you elaborate?"* or probes further.  
> **Team Readiness:** Even though each question lists a **Primary** and **Backup** speaker, **every team member must read all 40 questions**, especially Category 1 (DevOps Pipeline Integration).

---

## Category 1: DevOps Pipeline Integration (10 Questions — HIGHEST PRIORITY)

### Q1. Which exact stages of the DevOps lifecycle do Kubernetes and Minikube belong to?
- **20-Second Presentation Answer:** "In the 8-stage DevOps loop—Plan, Code, Build, Test, Release, Deploy, Operate, Monitor—**Kubernetes** primarily owns **Deploy and Operate**, handling zero-downtime rollouts, scaling, and self-healing. **Minikube** brings that exact same Kubernetes runtime left into **Code, Build, and Local Test**—enabling Shift-Left testing before code even hits CI."
- **Deep Technical Follow-Up:** "Kubernetes also bridges **Release** (consuming versioned OCI images and Helm charts) and **Monitor** (exposing `/metrics` and Pod/Node health telemetry to Prometheus, OpenTelemetry, and HPA). Meanwhile, Minikube can also run inside CI jobs (similar to `kind` or `k3d`) for ephemeral integration tests before promotion to Staging."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 1**

### Q2. How does a CI tool like GitHub Actions or Jenkins actually hand off an application to Kubernetes?
- **20-Second Presentation Answer:** "CI never pushes raw source code to Kubernetes. Instead, CI runs tests, builds an immutable Docker image tagged with the Git commit SHA or version, pushes it to a container registry like Docker Hub or GHCR, and then triggers CD—either by running `kubectl apply`/Helm directly (push) or by updating the image tag in a GitOps config repo that ArgoCD syncs into Kubernetes (pull)."
- **Deep Technical Follow-Up:** "Tagging images with immutable tags (e.g., `k8s-pulse:sha-9f3a21` instead of `:latest`) is critical: it guarantees reproducibility, forces Kubernetes to detect a Pod template change to trigger a RollingUpdate, and makes rollbacks deterministic."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 4**

### Q3. What is the difference between Push-Based CD and Pull-Based GitOps (e.g., ArgoCD or Flux)?
- **20-Second Presentation Answer:** "In **Push-Based CD**, an external CI server like Jenkins holds cluster credentials and pushes changes via `kubectl apply`. In **Pull-Based GitOps**, an operator like **ArgoCD** runs *inside* the cluster, watches a Git repository, and pulls changes automatically. GitOps is more secure because cluster admin keys never leave the cluster, and it continuously fixes configuration drift."
- **Deep Technical Follow-Up:** "If an engineer manually edits a live Deployment using `kubectl edit` during an incident, a Push pipeline never notices the drift. ArgoCD detects `OutOfSync` immediately and—when auto-self-heal is enabled—reverts the cluster back to Git's declared state, preserving full Git audit logs."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 2**

### Q4. Why bother using Minikube locally if we already have an automated CI/CD pipeline?
- **20-Second Presentation Answer:** "Because of the **Shift-Left** principle: waiting 5 to 10 minutes for a CI pipeline and Staging deployment just to discover a typo in a YAML selector, a bad Readiness Probe path, or a missing ConfigMap key wastes massive developer time. Minikube gives sub-second local feedback on a real Kubernetes API before you even commit."
- **Deep Technical Follow-Up:** "It also works completely offline and costs $0 in cloud compute. Developers can validate Ingress routing, RBAC permissions, resource limits, and rolling updates locally—catching deployment bugs at the cheapest possible phase of the SDLC."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 1**

### Q5. Where do Helm and Terraform fit compared to Kubernetes? Do they compete with K8s?
- **20-Second Presentation Answer:** "Not at all—they are complementary layers. **Terraform** provisions the cloud infrastructure *underneath* Kubernetes (VPCs, IAM roles, and the EKS/GKE cluster itself). **Helm** is the package manager *on top* of Kubernetes that templates YAML manifests across Dev, Staging, and Prod. **Kubernetes** is the runtime orchestrator executing the workloads."
- **Deep Technical Follow-Up:** "Think of it as a 3-layer stack: **Terraform** builds the highway (cloud infra + K8s cluster), **Helm/Kustomize** packages the delivery manifests (parameterizing replicas, domains, and image tags via `values.yaml`), and **Kubernetes** drives and manages the fleet of containers."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 5**

### Q6. How do Kubernetes and CI/CD prevent breaking production if a newly deployed image has a bug?
- **20-Second Presentation Answer:** "Through layered safeguards: first, CI runs automated tests and image vulnerability scans (like Trivy) before pushing; second, Kubernetes uses **Readiness Probes** and `maxUnavailable: 0` so a crashing new Pod never receives live traffic; and third, if a logic bug slips through, **instant rollbacks** (`kubectl rollout undo` or `git revert` in ArgoCD) restore the last good version in seconds."
- **Deep Technical Follow-Up:** "For even higher safety in enterprise pipelines, teams pair Kubernetes with **Canary Releases** (using Argo Rollouts or Istio/NGINX Ingress): routing only 5% of live traffic to `v2.0`, monitoring error rates in Prometheus, and automatically aborting and rolling back if HTTP 5xx latency spikes."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 4**

### Q7. How do you manage differences between Dev (Minikube), Staging, and Production without duplicating YAML?
- **20-Second Presentation Answer:** "We keep a single shared base definition of our manifests and override only environment-specific values—like replica counts, image tags, ConfigMaps, and Ingress domains—using **Helm `values.yaml` files** (`values-dev.yaml`, `values-prod.yaml`) or **Kustomize overlays**. The container image itself stays 100% identical across all environments."
- **Deep Technical Follow-Up:** "This follows the **12-Factor App** methodology ('Build, Release, Run'): build the container artifact once in CI, combine it with environment-specific ConfigMaps/Secrets at release time, and promote that exact immutable digest from Minikube to Staging to Production."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 4**

### Q8. How does monitoring (Prometheus & Grafana) integrate with Kubernetes in the DevOps feedback loop?
- **20-Second Presentation Answer:** "Prometheus runs inside the cluster and uses Kubernetes **Service Discovery** to automatically find and scrape `/metrics` endpoints from every Pod and Node. Grafana visualizes that telemetry in dashboards, Alertmanager pages engineers on anomalies, and Kubernetes' **Horizontal Pod Autoscaler (HPA)** can even consume those metrics to scale Pods automatically."
- **Deep Technical Follow-Up:** "Because Pods are ephemeral and change IPs constantly, static monitoring configs break. Prometheus solves this by querying the `kube-apiserver` via pod/service annotations (or Prometheus Operator `ServiceMonitor` CRDs) so new replicas are monitored the instant they start."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 2**

### Q9. How do you handle database schema migrations during a Kubernetes CI/CD deployment?
- **20-Second Presentation Answer:** "You should never run schema migrations inside every app replica startup because multiple Pods would race each other. Instead, teams use a **Kubernetes Job** (or a **Helm `pre-upgrade` hook / ArgoCD `PreSync` hook**) to execute the migration once cleanly before rolling out the new application Pods."
- **Deep Technical Follow-Up:** "For true zero-downtime upgrades, migrations must also be **backward-compatible** (the *Expand-and-Contract* pattern) so both `v1.0` and `v2.0` Pods can talk to the database simultaneously during the rolling update window."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 5**

### Q10. What are "ephemeral preview environments" in Kubernetes CI/CD?
- **20-Second Presentation Answer:** "Whenever a developer opens a GitHub Pull Request, CI automatically creates a temporary **Kubernetes Namespace** (e.g., `pr-142`), deploys the feature branch with a unique preview URL for QA and reviewers to test live, and automatically deletes the entire namespace the moment the PR is merged or closed."
- **Deep Technical Follow-Up:** "ArgoCD's **ApplicationSet Pull Request Generator** makes this trivial: it watches open PRs on GitHub, dynamically provisions isolated namespaces with resource quotas, and cleans up all Pods, Services, and Ingress rules automatically—saving cloud costs while eliminating staging bottlenecks."
- **Who Should Jump In:** Primary: **Member 3** | Backup: **Member 5**

---

## Category 2: Docker vs. Kubernetes vs. Minikube (6 Questions)

### Q11. Does Kubernetes replace Docker?
- **20-Second Presentation Answer:** "No—they solve different problems and work together. **Docker** is primarily used to *build, package, and share* container images, while **Kubernetes** *orchestrates* those containers across a cluster of machines. Even though Kubernetes now uses `containerd` directly instead of the old `dockershim` bridge, Docker-built OCI images run seamlessly on Kubernetes."
- **Deep Technical Follow-Up:** "In Kubernetes v1.24, the project removed `dockershim`—a translation layer between `kubelet` and Docker Engine—because `containerd` (which Docker itself uses under the hood) already implements the **Container Runtime Interface (CRI)** directly with less overhead. Developers still write Dockerfiles and run `docker build` every day."
- **Who Should Jump In:** Primary: **Member 1** | Backup: **Member 2**

### Q12. Why not just use Docker Compose instead of Kubernetes?
- **20-Second Presentation Answer:** "**Docker Compose** is fantastic for running multi-container apps on a **single machine** during development, but it doesn't orchestrate across multiple servers. It lacks multi-node scheduling, cluster-wide failover if a host dies, native zero-downtime rolling updates with readiness probes, RBAC, and automatic horizontal scaling."
- **Deep Technical Follow-Up:** "If your entire app is small enough to live comfortably on one server with minimal traffic, Docker Compose is genuinely simpler and better. The moment you need high availability across multiple hosts, automated failover, and zero-downtime scaling, Kubernetes wins."
- **Who Should Jump In:** Primary: **Member 1** | Backup: **Member 5**

### Q13. Why did Kubernetes beat Docker Swarm in industry adoption?
- **20-Second Presentation Answer:** "Docker Swarm was easier to set up initially, but **Kubernetes** won because of its **extensible declarative architecture**, backing by Google and the vendor-neutral **CNCF**, and an unmatched ecosystem—Helm, ArgoCD, Prometheus, Istio, and first-class managed services on AWS (EKS), GCP (GKE), and Azure (AKS)."
- **Deep Technical Follow-Up:** "Kubernetes' **Custom Resource Definitions (CRDs)** and Operator pattern allow teams to extend the Kubernetes API itself to manage databases, service meshes, ML pipelines, and GitOps controllers natively—something Swarm was never designed for."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 1**

### Q14. Why can't we just run Minikube in production?
- **20-Second Presentation Answer:** "Minikube is a **single-node** tool designed strictly for local development and testing. If that one host crashes, both your Control Plane and every application Pod die simultaneously—there is zero high availability, no multi-node `etcd` quorum, no cloud-managed security/IAM, and no production SLA."
- **Deep Technical Follow-Up:** "Production Kubernetes requires at least 3 Control Plane nodes (for odd-numbered Raft consensus quorum in `etcd`), multiple Worker Nodes spread across availability zones, automated backups, TLS certificate rotation, and production networking/ingress—which is why teams use managed EKS, GKE, or AKS."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 2**

### Q15. Are there alternatives to Minikube for running local Kubernetes? How do they compare?
- **20-Second Presentation Answer:** "Yes—the main alternatives are **Kind** (Kubernetes in Docker, great for fast multi-node CI tests), **k3s/k3d** (ultra-lightweight distribution built by Rancher for edge/IoT and low-RAM laptops), and **Docker Desktop's built-in Kubernetes**. We chose **Minikube** because it is an official Kubernetes SIG project with rich one-command addons (`dashboard`, `ingress`, `metrics-server`) and flexible drivers."
- **Deep Technical Follow-Up:** "Minikube actually supports a `--nodes` flag for lightweight multi-node simulation too, though `Kind` is often preferred inside GitHub Actions runners for CI speed while Minikube shines for interactive developer workflows and teaching."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 1**

### Q16. Does Minikube run a "fake" or simplified Kubernetes, or is it real Kubernetes?
- **20-Second Presentation Answer:** "It runs **100% real, CNCF-conformant Kubernetes**. Inside Minikube's container or VM, you get the exact same `kube-apiserver`, `etcd`, `kube-scheduler`, `kube-controller-manager`, `kubelet`, and `kube-proxy` binaries—just consolidated onto one node so your manifests behave identically when moved to the cloud."
- **Deep Technical Follow-Up:** "You can even verify this live with `kubectl get pods -n kube-system`, which lists the actual Control Plane static pods (`etcd-minikube`, `kube-apiserver-minikube`, `kube-scheduler-minikube`, `kube-controller-manager-minikube`) and CoreDNS running inside the node."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 4**

---

## Category 3: Architecture & Internals (8 Questions)

### Q17. What happens step-by-step from the moment you run `kubectl apply -f deployment-v1.yaml` until a container is running?
- **20-Second Presentation Answer:** "First, `kubectl` sends an HTTPS request to **`kube-apiserver`**, which authenticates, authorizes, validates the YAML, and saves the desired state to **`etcd`**. Next, the **Deployment** and **ReplicaSet Controllers** create Pod objects; **`kube-scheduler`** assigns each Pod to a Worker Node; and **`kubelet`** on that node instructs **`containerd`** to start the containers and report status back."
- **Deep Technical Follow-Up:** "Notice the **event-driven Watch pattern**: no component directly commands another synchronously. Every controller watches `kube-apiserver` for state changes, acts on its small piece of responsibility, and updates the API server—making the entire system resilient if any single controller restarts."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 4**

### Q18. What happens if `etcd` goes down in a Kubernetes cluster?
- **20-Second Presentation Answer:** "Existing running Pods keep serving user traffic because `kubelet` and `kube-proxy` continue running on Worker Nodes—**however**, the Control Plane loses its brain: you cannot schedule new Pods, scale, perform rollouts, or heal crashed Pods until `etcd` recovers."
- **Deep Technical Follow-Up:** "Because `etcd` uses the **Raft consensus algorithm**, production clusters run an odd number of `etcd` members (3 or 5) across Availability Zones so the cluster tolerates 1 or 2 node failures without losing quorum—and regular automated `etcd` snapshots are mandatory for disaster recovery."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 5**

### Q19. What is the exact difference between a Pod and a Container?
- **20-Second Presentation Answer:** "A **Container** is an isolated Linux process packaged with its runtime dependencies. A **Pod** is Kubernetes' smallest scheduling wrapper around one or more tightly coupled containers that **share the exact same IP address (network namespace)** and **storage volumes**, communicating over `localhost`."
- **Deep Technical Follow-Up:** "90% of Pods run a single container, but multi-container Pods power key cloud-native patterns like **Sidecars** (e.g., an Envoy service-mesh proxy or Fluentd log shipper running beside your app container) and **Init Containers** (running setup tasks before the main app starts)."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 1**

### Q20. What is the difference between a Readiness Probe and a Liveness Probe?
- **20-Second Presentation Answer:** "A **Readiness Probe** controls **traffic**: if it fails, Kubernetes removes the Pod from the Service load balancer so no users hit it, without killing it. A **Liveness Probe** controls **restarts**: if it fails, `kubelet` assumes the app is deadlocked and restarts the container automatically."
- **Deep Technical Follow-Up:** "There is also a third probe—the **Startup Probe**—used for slow-booting legacy apps (like heavy Java/Spring services) so `livenessProbe` doesn't prematurely kill a container that simply takes 45 seconds to warm up."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 2**

### Q21. How does Kubernetes Service load-balancing actually work under the hood with `kube-proxy`?
- **20-Second Presentation Answer:** "A Service isn't a physical proxy container; it's a virtual IP backed by an **Endpoints / EndpointSlice** list of all Ready Pod IPs matching its label selector. **`kube-proxy`** runs on every node and programs Linux kernel **`iptables` or `IPVS`** rules that intercept traffic to that Service IP (or NodePort) and randomly/round-robin forward packets straight to healthy Pod IPs."
- **Deep Technical Follow-Up:** "In large clusters (thousands of Services), `iptables` rule lists become $O(N)$ linear scans, so modern clusters use **`IPVS`** ($O(1)$ hash tables) or **eBPF** (via Cilium) which bypasses `kube-proxy` entirely for ultra-low-latency kernel-level routing."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 4**

### Q22. Why do we use a Deployment instead of creating Pods or ReplicaSets directly?
- **20-Second Presentation Answer:** "A standalone **Pod** is never recreated if it crashes or its node dies. A **ReplicaSet** maintains a fixed replica count, but it cannot smoothly update your app to a new version. A **Deployment** sits above ReplicaSets to orchestrate **declarative rolling updates** and preserve revision history for **instant rollbacks**."
- **Deep Technical Follow-Up:** "When you update a Deployment's image from `1.0` to `2.0`, the Deployment creates a *second* ReplicaSet for `2.0`, scales it up while scaling the `1.0` ReplicaSet down to `0`, and keeps that `0`-replica `1.0` ReplicaSet cached (up to `revisionHistoryLimit`) so `kubectl rollout undo` is near-instant."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 4**

### Q23. What is the difference between `resources.requests` and `resources.limits` in a Pod spec?
- **20-Second Presentation Answer:** "**`requests`** is the guaranteed minimum CPU and memory **`kube-scheduler`** uses to decide which Worker Node has room for the Pod. **`limits`** is the hard ceiling the container cannot exceed—if it exceeds CPU limit it gets throttled; if it exceeds memory limit it gets terminated with **`OOMKilled`**."
- **Deep Technical Follow-Up:** "Setting requests and limits properly prevents the 'noisy neighbor' problem where one memory-leaking microservice starves every other Pod on the same node, and it is also required for the **Horizontal Pod Autoscaler (HPA)** to calculate percentage CPU utilization."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 4**

### Q24. How do Pods inside a cluster find and talk to each other by name?
- **20-Second Presentation Answer:** "Kubernetes runs an internal DNS server called **CoreDNS** inside `kube-system`. Every Service automatically gets a stable DNS record—like `k8s-pulse-svc` within the same namespace, or `k8s-pulse-svc.default.svc.cluster.local` across namespaces—so microservices never hardcode fragile Pod IP addresses."
- **Deep Technical Follow-Up:** "When a Pod starts, `kubelet` injects `/etc/resolv.conf` pointing to the CoreDNS Service IP with search domains, enabling transparent service discovery across the entire cluster."
- **Who Should Jump In:** Primary: **Member 2** | Backup: **Member 4**

---

## Category 4: Demo-Specific Questions (`k8s-pulse`) (6 Questions)

### Q25. Why did your `deployment-v1.yaml` and `deployment-v2.yaml` set `imagePullPolicy: Never`?
- **20-Second Presentation Answer:** "Because we built `k8s-pulse:1.0` and `k8s-pulse:2.0` **locally directly inside Minikube's container runtime** (via `minikube docker-env` / `minikube image load`) rather than uploading them to Docker Hub. Setting `imagePullPolicy: Never` tells `kubelet` to use our local image immediately—otherwise Kubernetes would try to reach Docker Hub and fail with `ImagePullBackOff`."
- **Deep Technical Follow-Up:** "In production CI/CD, you would **never** use `Never`; you push tagged images to a private registry (GHCR/ECR/Docker Hub) and use `IfNotPresent` (with immutable version/SHA tags) or `Always`."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 3**

### Q26. During your live rolling update from `v1.0` to `v2.0`, what happened to active user requests?
- **20-Second Presentation Answer:** "Zero requests failed. Because we configured **`maxUnavailable: 0`**, **`maxSurge: 1`**, and a **`readinessProbe`**, Kubernetes started one `v2.0` Emerald Pod, waited until it passed health checks and joined the Service endpoints, and *only then* drained and terminated one `v1.0` Blue Pod—repeating until all 4 Pods were upgraded."
- **Deep Technical Follow-Up:** "During that brief transition window, both `v1.0` and `v2.0` Pods share the `app: k8s-pulse` Service selector, which is why our live UI visibly transitioned smoothly from Blue to Emerald without a single HTTP 502/503 error."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 2**

### Q27. Why did you explicitly configure `maxUnavailable: 0` instead of keeping Kubernetes' default (25%)?
- **20-Second Presentation Answer:** "With the default `maxUnavailable: 25%`, Kubernetes is allowed to immediately terminate one of our 4 Pods before a replacement is ready, temporarily dropping capacity to 75%. Setting **`maxUnavailable: 0`** with **`maxSurge: 1`** guarantees we maintain **100% full capacity** throughout the entire rollout."
- **Deep Technical Follow-Up:** "The trade-off is that your cluster briefly needs enough spare CPU/RAM to schedule 1 extra Surge Pod (`4 + 1 = 5` Pods) during the deployment—a classic capacity-vs-availability trade-off."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 2**

### Q28. How did `kubectl rollout undo deployment/k8s-pulse` know what `v1.0` looked like?
- **20-Second Presentation Answer:** "When we updated to `v2.0`, Kubernetes did **not** delete the old `v1.0` ReplicaSet—it simply scaled it down to `0` replicas and kept its exact Pod template snapshot in `etcd` (controlled by `revisionHistoryLimit`). Running `rollout undo` just scales that preserved `v1.0` ReplicaSet back up while scaling `v2.0` down."
- **Deep Technical Follow-Up:** "You can inspect every stored revision with `kubectl rollout history deployment/k8s-pulse`, and even jump back to a specific older revision using `--to-revision=<N>`."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 2**

### Q29. Why did `k8s-pulse-svc` use `type: NodePort` on port `30080` instead of `LoadBalancer` or `Ingress`?
- **20-Second Presentation Answer:** "Because `LoadBalancer` requires a cloud provider (like AWS ELB or GCP LB) to allocate an external public IP, which doesn't exist natively on a laptop without running `minikube tunnel`. **`NodePort` (`30080`)** is the cleanest, zero-dependency way to expose a Service directly from Minikube's Node IP for local development and live demos."
- **Deep Technical Follow-Up:** "Kubernetes reserves ports `30000–32767` specifically for NodePorts so they don't collide with standard OS/system ports. In production, we keep Services as internal `ClusterIP` and put a single HTTPS **Ingress** (or Gateway API) controller in front of them."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 2**

### Q30. When you ran `kubectl scale` (imperative) during the demo, isn't that risky in a declarative GitOps workflow?
- **20-Second Presentation Answer:** "Great catch! In our demo we used `kubectl scale` for speed and visual clarity, **but in production GitOps**, manually scaling imperatively causes drift—ArgoCD would immediately revert it back to the replica count in Git. In production, you either edit `replicas:` in Git or delegate scaling dynamically to a **Horizontal Pod Autoscaler (HPA)**."
- **Deep Technical Follow-Up:** "When using HPA with ArgoCD, teams configure ArgoCD to ignore differences in `spec.replicas` so Git manages the Deployment spec while HPA dynamically adjusts live replica counts between `minReplicas` and `maxReplicas`."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 3**

---

## Category 5: Real-World, Networking, Security & State (5 Questions)

### Q31. Since Pods are ephemeral, how do teams run stateful applications like databases in Kubernetes?
- **20-Second Presentation Answer:** "Instead of a Deployment, stateful workloads use a **`StatefulSet`** paired with **PersistentVolumes (PV)** and **PersistentVolumeClaims (PVC)**. A StatefulSet gives each Pod a sticky identity (`postgres-0`, `postgres-1`), stable network hostname, ordered startup/shutdown, and a dedicated persistent disk that survives Pod restarts."
- **Deep Technical Follow-Up:** "That said, managing backups, replication failover, and major version upgrades for production databases inside K8s still requires specialized **Kubernetes Operators** (like CloudNativePG) or high SRE maturity—which is why many teams run stateless microservices on K8s while using managed cloud databases like AWS RDS."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 2**

### Q32. Are Kubernetes `Secret` objects actually encrypted and secure by default?
- **20-Second Presentation Answer:** "Not by default—that's a very common security trap! By default, Kubernetes Secrets are only **Base64-encoded** (not encrypted) in `etcd` and can be decoded by anyone with read access. To secure them in production, teams enable **encryption at rest in `etcd`**, enforce strict **RBAC**, and use external secret managers like **HashiCorp Vault** or **AWS Secrets Manager**."
- **Deep Technical Follow-Up:** "Also, you should never commit plain Kubernetes Secret YAMLs into a GitOps repository; teams use tools like **External Secrets Operator (ESO)** or **Bitnami Sealed Secrets** to keep plaintext credentials completely out of Git."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 3**

### Q33. How does Kubernetes enforce security and access control across multiple teams sharing one cluster?
- **20-Second Presentation Answer:** "Through three main layers: **Namespaces** logically separate teams and environments; **RBAC (Role-Based Access Control)** restricts who (or which ServiceAccount) can read, create, or delete specific resources; and **NetworkPolicies** act as a software firewall controlling which Pods are allowed to talk to each other."
- **Deep Technical Follow-Up:** "Teams also add **Pod Security Standards** (blocking containers from running as `root`), **ResourceQuotas** (so one team can't exhaust cluster CPU/RAM), and image admission policies (like Kyverno or OPA Gatekeeper) that reject unsigned or vulnerable container images."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 2**

### Q34. What is the difference between self-managed Kubernetes and managed Kubernetes like AWS EKS, GCP GKE, or Azure AKS?
- **20-Second Presentation Answer:** "In **self-managed Kubernetes**, your team installs, secures, patches, backs up `etcd`, and keeps the Control Plane highly available yourself. In **managed Kubernetes (EKS, GKE, AKS)**, the cloud provider runs and patches the entire Control Plane for you—your team focuses purely on your Worker Nodes and applications."
- **Deep Technical Follow-Up:** "Cloud providers even offer serverless node options like **GKE Autopilot** or **AWS Fargate for EKS**, eliminating Worker Node OS patching too—while still keeping standard Kubernetes YAML portability so you aren't locked into a single vendor."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 1**

### Q35. How does Horizontal Pod Autoscaling (HPA) differ from Cluster Autoscaler?
- **20-Second Presentation Answer:** "**HPA** scales the number of **Pods** up or down inside existing nodes based on metrics like CPU, memory, or HTTP requests per second. **Cluster Autoscaler** scales the underlying **Worker Nodes (VMs)**—adding a new cloud server when Pods are stuck `Pending` due to lack of capacity, and removing idle nodes to save money."
- **Deep Technical Follow-Up:** "In production they work as a two-tier elastic loop: traffic spikes → HPA adds Pods → if nodes fill up, Pods go `Pending` → Cluster Autoscaler (or **Karpenter**) provisions a fresh EC2/GCE node within ~60 seconds → `kube-scheduler` places the pending Pods onto it."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 2**

---

## Category 6: Limitations & Trade-Offs (5 Questions)

### Q36. When should a software engineering team explicitly choose NOT to use Kubernetes?
- **20-Second Presentation Answer:** "You should **skip Kubernetes** if you have a small team (under ~5–10 engineers), a simple monolith or 1–3 microservices, low or predictable traffic, or an early-stage MVP where shipping product features matters more than infrastructure. In those cases, **Docker Compose**, **AWS App Runner**, **Google Cloud Run**, or **Render/Fly.io** will deliver 90% of the benefit at 10% of the complexity."
- **Deep Technical Follow-Up:** "Kubernetes pays off when you have multiple independent microservices, frequent multi-team deployments, strict uptime/autoscaling needs, or hybrid/multi-cloud requirements. Adopting it too early is classic premature optimization."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 1**

### Q37. How do real engineering teams tame Kubernetes' infamous "YAML sprawl"?
- **20-Second Presentation Answer:** "Nobody maintains hundreds of copy-pasted raw YAML files by hand in production. Teams standardize templates using **Helm Charts** (parameterized packages) or **Kustomize** (base + environment overlays), and validate manifests automatically in CI using linters like `kubeconform` or `kubectl --dry-run=server`."
- **Deep Technical Follow-Up:** "Platform engineering teams often create one internal 'golden Helm chart' shared across all microservices—so a product developer only edits a 15-line `values.yaml` (image, port, replicas, env vars) instead of writing 200 lines of boilerplate Kubernetes YAML."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 3**

### Q38. What are the biggest cost traps when running Kubernetes in the cloud?
- **20-Second Presentation Answer:** "Three main traps: **over-provisioned Pod `requests`** that leave paid cloud nodes mostly idle, **forgetting to scale down** dev/staging clusters overnight, and hidden **Control Plane + LoadBalancer + cross-AZ network transfer fees** (e.g., creating a separate cloud LoadBalancer per Service instead of sharing one Ingress)."
- **Deep Technical Follow-Up:** "FinOps tools like **OpenCost** or **Kubecost**, combined with Vertical Pod Autoscaler (VPA) right-sizing and sharing a single Ingress Controller across services, typically cut cloud Kubernetes bills by 30–50%."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 3**

### Q39. Why is debugging a failing application in Kubernetes harder than on a regular VM?
- **20-Second Presentation Answer:** "Because Pods are ephemeral and distributed across nodes: if a Pod crashes and gets deleted, its in-container log files disappear with it, and traffic hops across Services, DNS, `kube-proxy`, and Ingress layers. Teams solve this with centralized logging (Loki/ELK), `kubectl describe pod`, `kubectl logs --previous`, and distributed tracing."
- **Deep Technical Follow-Up:** "In our local workflow, `kubectl get events --sort-by=.lastTimestamp`, `kubectl describe pod <name>`, and `kubectl logs <pod> --previous` are the three fastest diagnostic commands to pinpoint `CrashLoopBackOff`, `ImagePullBackOff`, or `OOMKilled`."
- **Who Should Jump In:** Primary: **Member 4** | Backup: **Member 2**

### Q40. What is the single biggest lesson a software engineering student should take away about Kubernetes?
- **20-Second Presentation Answer:** "That Kubernetes isn't just a container runner—it's a **declarative reconciliation engine** that turns operations (scaling, self-healing, zero-downtime releases) into version-controlled software engineering. And with **Minikube**, any student can learn and test the exact same production-grade workflow on their laptop for free."
- **Deep Technical Follow-Up:** "Understanding *declarative desired state*, *immutable artifacts*, and *Shift-Left environment parity* transfers directly to every modern cloud platform—even if your future company uses Serverless or ECS instead of raw Kubernetes."
- **Who Should Jump In:** Primary: **Member 5** | Backup: **Member 1**
