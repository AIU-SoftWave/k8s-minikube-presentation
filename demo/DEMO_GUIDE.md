# `k8s-pulse` — Complete 4-Minute Live Kubernetes (Minikube) Demo Guide

> **Course:** Advanced Software Engineering — Tool Presentation & Discussion on Kubernetes (Minikube)  
> **Presenter:** Member 4 (Practical Demonstration — **4:00 minutes live**)  
> **Demo App:** `k8s-pulse` (Zero-dependency Python 3.11+ dashboard + live load-balancer visualizer)

---

## 1. Prerequisites & Installation

You need three tools installed on your presentation laptop: **Docker Desktop**, **Minikube**, and **kubectl**.

### Windows (PowerShell — Recommended via `winget`)
```powershell
winget install Docker.DockerDesktop
winget install Kubernetes.minikube
winget install Kubernetes.kubectl
```
1. Launch **Docker Desktop** and wait until the bottom-left whale icon turns **green** ("Engine running").
2. Open a fresh **Windows Terminal (PowerShell)** and verify:
   ```powershell
   docker --version
   minikube version
   kubectl version --client
   ```

### Linux / WSL2 (Ubuntu / Debian)
```bash
# 1. Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -Ls https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

# 2. Install Minikube
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube

# 3. Verify Docker, Minikube, and kubectl
docker --version && minikube version && kubectl version --client
```

---

## 2. 15-Minute Pre-Flight Checklist (BEFORE Walking Up to Present!)

> **Golden Rule of Live Demos:** Never build Docker images or start Minikube for the first time in front of the audience. Warm everything up 15 minutes early!

1. **Navigate to the project root** (`K8s Presentaion/`):
   ```bash
   # Linux / macOS / WSL:
   bash demo/scripts/setup.sh
   ```
   ```powershell
   # Windows PowerShell:
   powershell -ExecutionPolicy Bypass -File demo\scripts\setup.ps1
   ```
   This script automatically:
   - Verifies `docker`, `minikube`, and `kubectl`
   - Starts Minikube if it is not running
   - Builds both **`k8s-pulse:v1.0`** (Blue UI) and **`k8s-pulse:v2.0`** (Emerald UI) directly inside Minikube's Docker daemon (zero internet needed during the demo!)

2. **Do one quick rehearsal**, then **reset the cluster** in 2 seconds so you start clean on stage:
   ```bash
   # Linux / macOS / WSL:
   bash demo/scripts/cleanup.sh
   ```
   ```powershell
   # Windows PowerShell:
   powershell -ExecutionPolicy Bypass -File demo\scripts\cleanup.ps1
   ```

3. **Set up your screen layout for maximum audience impact:**
   - **Left half of screen:** Terminal with **large font (18–20pt)**, dark theme, already `cd`'d into the project root directory.
   - **Right half of screen:** Empty browser window ready to paste the `minikube service` URL.
   - **Extra Terminal Tab (Windows Docker driver):** Keep a second tab handy solely for `minikube service k8s-pulse-svc --url` (on Windows Docker driver, that command holds an active tunnel open — leave it running in Tab 2 while typing `kubectl` commands in Tab 1!).
   - Turn on **Do Not Disturb** mode to silence notifications.

---

## 3. Exact 4-Minute Live Demo Script

Every command below is run from the **project root** (`K8s Presentaion/`).  
*(Namespace is `default` so every command stays short, clean, and readable.)*

---

### `0:00 – 0:30` — Step 1: Verify the Local Minikube Cluster

**What to run:**
```bash
minikube status
kubectl get nodes
```

**Expected output:**
```text
minikube
type: Control Plane
host: Running
kubelet: Running
apiserver: Running
kubeconfig: Configured

NAME       STATUS   ROLES           AGE   VERSION
minikube   Ready    control-plane   15m   v1.31.x
```

**What to SAY out loud:**
> *"Now let's see Kubernetes in action live using Minikube — a real, single-node Kubernetes cluster running locally on this laptop. As you can see, the control plane, kubelet, and API server are all healthy and our node is Ready."*

---

### `0:30 – 1:15` — Step 2 & 3: Deploy `k8s-pulse` v1.0 & Start Live Load-Balancing

**What to run (Terminal Tab 1):**
```bash
kubectl apply -f demo/k8s/configmap.yaml -f demo/k8s/deployment-v1.yaml -f demo/k8s/service.yaml
kubectl get pods,svc
```

**Expected output:**
```text
configmap/k8s-pulse-config created
deployment.apps/k8s-pulse created
service/k8s-pulse-svc created

NAME                            READY   STATUS    RESTARTS   AGE
pod/k8s-pulse-xxxxxxxxx-aaaaa   1/1     Running   0          6s
pod/k8s-pulse-xxxxxxxxx-bbbbb   1/1     Running   0          6s

NAME                    TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)        AGE
service/k8s-pulse-svc   NodePort    10.104.xx.xx    <none>        80:30080/TCP   6s
```

**Expose & open in browser (run in Terminal Tab 2 on Windows, or Tab 1 on Linux):**
```bash
minikube service k8s-pulse-svc --url
```
Copy the printed URL (e.g., `http://127.0.0.1:xxxxx` or `http://192.168.49.2:30080`), open it in the right-hand browser window, and click **"▶ Start Live Traffic (2 req/sec)"**.

**What to SAY out loud:**
> *"With one declarative `kubectl apply`, we deployed three objects: a ConfigMap injecting our banner message, a Deployment asking for 2 replicas of `k8s-pulse:v1.0`, and a NodePort Service on port 30080. On the right, notice the Kubernetes Blue v1.0 dashboard. When I start live traffic, watch the bar chart — kube-proxy is automatically load-balancing requests 50/50 across both Pod hostnames in real time."*

---

### `1:15 – 2:00` — Step 4: Horizontal Scaling Live (2 → 4 Pods)

**What to run (Terminal Tab 1):**
```bash
kubectl scale deployment k8s-pulse --replicas=4
kubectl get pods
```

**Expected output:**
```text
deployment.apps/k8s-pulse scaled

NAME                            READY   STATUS    RESTARTS   AGE
pod/k8s-pulse-xxxxxxxxx-aaaaa   1/1     Running   0          50s
pod/k8s-pulse-xxxxxxxxx-bbbbb   1/1     Running   0          50s
pod/k8s-pulse-xxxxxxxxx-ccccc   1/1     Running   0          5s
pod/k8s-pulse-xxxxxxxxx-ddddd   1/1     Running   0          5s
```

**Watch the Browser:** Within ~3 seconds (as soon as `/healthz` readiness probes pass), **2 new Pod bars automatically appear** in the visualizer and traffic spreads cleanly across all **4 Pods**!

**What to SAY out loud:**
> *"Suppose traffic spikes during exam registration. I tell Kubernetes I want 4 replicas instead of 2. Notice I didn't touch a load balancer config or restart anything — as soon as the new Pods pass their `/healthz` readiness probe, the Service automatically adds them to the pool and splits live traffic across all 4 Pods."*

---

### `2:00 – 2:45` — Step 5: Self-Healing Live (Kill a Pod!)

**What to run (copy any Pod name from the previous output):**
```bash
kubectl delete pod <paste-one-pod-name-here>
kubectl get pods
```

**Tip for even faster typing (deletes the first Pod automatically — zero copy-pasting!):**
```bash
# Linux / macOS / WSL:
kubectl delete pod $(kubectl get pods -l app=k8s-pulse -o jsonpath='{.items[0].metadata.name}') && kubectl get pods
```
```powershell
# Windows PowerShell:
kubectl delete pod (kubectl get pods -l app=k8s-pulse -o jsonpath='{.items[0].metadata.name}') ; kubectl get pods
```

**Expected output:**
You immediately see the deleted Pod gone (or `Terminating`) and a **brand-new Pod with a new random suffix** already `ContainerCreating` → `Running` (`AGE: 2s`)!

**Optional Browser Crowd-Pleaser (5 seconds):**
Click the red **"⚡ Simulate Pod Crash (/crash)"** button at the bottom of the dashboard, confirm, and run `kubectl get pods` — point to the `RESTARTS: 1` column showing container-level self-healing!

**What to SAY out loud:**
> *"What if a Pod crashes or a container dies? I just deleted a live Pod manually. Because Kubernetes continuously reconciles Actual State against our Desired State of 4 replicas, the ReplicaSet controller instantly spins up a replacement Pod — and notice our 'Dropped Requests' counter stays at zero."*

---

### `2:45 – 3:45` — Step 6: Zero-Downtime Rolling Update (`v1.0` → `v2.0`) & Instant Rollback

**Leave "Live Traffic" RUNNING in the browser!**

**What to run (Terminal Tab 1):**
```bash
kubectl apply -f demo/k8s/deployment-v2.yaml
kubectl rollout status deployment/k8s-pulse
```

*(Note: `deployment-v2.yaml` updates the image to `k8s-pulse:v2.0` with `maxSurge: 1` and `maxUnavailable: 0`, and reconciles cleanly to 2 replicas so the rollout finishes in ~6 seconds! If you prefer keeping all 4 replicas during the rollout, run `kubectl set image deployment/k8s-pulse k8s-pulse=k8s-pulse:v2.0` instead.)*

**Expected output:**
```text
deployment.apps/k8s-pulse configured
Waiting for deployment "k8s-pulse" rollout to finish: 1 old replicas are pending termination...
deployment "k8s-pulse" successfully rolled out
```

**Watch the Browser:**
1. Green **`v2.0` bars** appear right alongside the Blue `v1.0` bars!
2. The **"Rolling Update Detected!"** banner lights up while **Dropped Requests stays `0`**.
3. Click **"Reload to Switch UI Theme"** (or press `F5`) → the entire dashboard transforms into the glowing **Emerald/Cyan `v2.0 — Zero-Downtime Rolling Update!`** theme!

**Now demo Instant Rollback (10 seconds):**
```bash
kubectl rollout undo deployment/k8s-pulse
kubectl rollout status deployment/k8s-pulse
```
Refresh the browser once → we're safely back on **Kubernetes Blue `v1.0`**!

**What to SAY out loud:**
> *"Now let's ship version 2.0 to production with zero downtime. Our manifest configures `maxSurge: 1` and `maxUnavailable: 0` plus graceful `SIGTERM` draining. Watch the visualizer on the right — Emerald `v2.0` Pods come online and pass health checks before `v1.0` Pods shut down, with ZERO dropped requests. I'll hit refresh — and there's our new Emerald v2.0 release! And if we ever discover a bug in production, one command — `kubectl rollout undo` — instantly rolls us back to v1.0."*

---

### `3:45 – 4:00` — Wrap-Up & Handoff

**What to SAY out loud:**
> *"In under four minutes, using only standard YAML manifests and local Minikube, we demonstrated declarative deployment, ConfigMap injection, automatic load balancing, horizontal scaling, self-healing, zero-downtime rolling updates, and instant rollback. I'll now hand over to Member 5 to compare Kubernetes with alternatives and summarize our key takeaways."*

---

## 4. Optional Bonus Demos (Great for Q&A!)

If the professor or classmates ask deeper questions during Q&A, you have three ready-to-run bonuses:

1. **Kubernetes Web Dashboard:**
   ```bash
   minikube dashboard
   ```
   Opens the official Kubernetes GUI showing Deployments, ReplicaSets, Pods, Services, ConfigMaps, and CPU/Memory graphs.

2. **Inspect Pod Events, Probes, and ConfigMap Env Vars:**
   ```bash
   kubectl describe deployment k8s-pulse
   kubectl logs -l app=k8s-pulse --tail=15
   ```

3. **Horizontal Pod Autoscaler (CPU-Based Auto-Scaling):**
   ```bash
   minikube addons enable metrics-server
   kubectl apply -f demo/k8s/hpa.yaml
   kubectl get hpa
   ```

---

## 5. Troubleshooting & Emergency Plan B

| Symptom | Cause | Instant Fix |
| :--- | :--- | :--- |
| **`ImagePullBackOff` or `ErrImageNeverPull`** | The images were built in host Docker instead of Minikube's Docker daemon (or weren't built yet). | Run `bash demo/scripts/setup.sh` (or `setup.ps1`). Our manifests intentionally set `imagePullPolicy: Never` so Minikube never attempts to pull `k8s-pulse` from Docker Hub. |
| **`minikube service k8s-pulse-svc --url` hangs / browser can't reach URL on Windows** | On Windows with Docker Desktop driver, Minikube runs a local port tunnel that closes if you press `Ctrl+C`. | Run `minikube service k8s-pulse-svc --url` in a **dedicated second terminal tab** and leave it open! *(Note: `kubectl port-forward svc/k8s-pulse-svc 8080:80` also works as a backup, though port-forward pins to 1 Pod instead of load-balancing across all Pods.)* |
| **Traffic only hits 1 Pod in the visualizer** | Browser cached response or using `kubectl port-forward`. | Use the URL from `minikube service k8s-pulse-svc --url` (never `port-forward` for the load-balancing part). Our `server.py` already sends `Connection: close` and `Cache-Control: no-store` so kube-proxy round-robins cleanly. |
| **`error: the path "demo/k8s/..." does not exist`** | Terminal is currently inside `demo/` instead of project root. | Either `cd ..` to project root or drop the `demo/` prefix (e.g., `kubectl apply -f k8s/deployment-v1.yaml`). |
| **Minikube cluster seems stuck** | Laptop slept or Docker Desktop restarted. | Run `minikube start --driver=docker` then re-run `setup.sh` / `setup.ps1`. |

### Emergency Plan B (If Venue Laptop / Docker Freezes!)
Do **not** panic! Open **`presentation/index.html`** and jump straight to **Slide 11 (Interactive Kubernetes Cluster Simulator)**. It simulates the exact same workflow — deploying `v1.0`, scaling replicas, killing Pods for self-healing, and performing a zero-downtime `v1.0` → `v2.0` rolling update — completely offline inside the browser!
