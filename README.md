# Kubernetes (Minikube) — Tool Presentation & Discussion Hub

Complete **A-to-Z** presentation kit for a **5-member team** presenting **Kubernetes (Minikube)** for Advanced Software Engineering (**15-minute presentation + 5-minute discussion & Q&A**).

---

## Project Structure

```text
K8s Presentaion/
├── README.md                                  # You are here — master guide & quick start
├── presentation/
│   ├── index.html                             # Flagship Animated Interactive HTML5 Deck (offline-ready)
│   ├── Kubernetes_Minikube_Presentation.pptx  # Native 16:9 PowerPoint Deck (transitions + speaker notes)
│   ├── build_pptx.py                          # Reproducible generator script to customize & rebuild .pptx
│   └── assets/                                # Custom Kubernetes-themed visual artwork
├── demo/
│   ├── app/                                   # Zero-dependency `k8s-pulse` web app (v1.0 Blue -> v2.0 Emerald) + Dockerfile
│   ├── k8s/                                   # Kubernetes YAML manifests (ConfigMap, Deployments v1/v2, Service, HPA)
│   ├── scripts/                               # Pre-flight setup & cleanup scripts (.sh for Linux/WSL/Mac, .ps1 for Windows)
│   └── DEMO_GUIDE.md                          # Step-by-step 4-minute live demo script, pre-flight checklist & Plan B
└── study-guide/
    ├── FULL_STUDY_GUIDE.md                    # Complete A-to-Z technical study guide for all 5 team members
    ├── SPEAKER_SCRIPTS.md                     # Timed 15-minute slide-by-slide speaking scripts & handoff cues
    ├── QA_PREP_BANK.md                        # 40 anticipated instructor & audience Q&As (heavy DevOps Pipeline focus)
    └── CHEAT_SHEET.md                         # 1-page printable quick reference (kubectl, minikube, YAML, glossary)
```

---

## Team Division & 15-Minute Pacing

| Member | Slides | Time | Section | Key Deliverable Focus |
| :--- | :---: | :---: | :--- | :--- |
| **Member 1** | 1–3 | 2.5 min | **Introduction & Purpose** | Container chaos at scale, what Kubernetes & Minikube solve |
| **Member 2** | 4–6 | 3.0 min | **Technical Understanding** | Control Plane, Worker Nodes, Objects, Reconciliation Loop, Minikube internals |
| **Member 3** | 7–9 | 3.0 min | **DevOps Pipeline Integration** | Shift-Left Minikube (Code/Test) + Production K8s (Deploy/Operate) & CI/CD tools |
| **Member 4** | 10–11 + Live | 4.0 min | **Practical Demonstration** | Live `k8s-pulse` demo on Minikube: deploy, scale, self-heal, rolling update & rollback |
| **Member 5** | 12–15 | 2.5 min | **Real-World, Pros & Cons, Wrap-Up** | Microservices, Multi-Cloud (EKS/GKE/AKS), Benefits, Limitations & Q&A kickoff |
| **All 5** | — | +5.0 min | **Discussion & Q&A** | Every member prepped on the entire tool via `study-guide/QA_PREP_BANK.md` |

---

## Quick Start Before Presenting

### 1. Choose Your Presentation Format
* **Option A — Interactive Animated Deck (Recommended):** Double-click `presentation/index.html` in Chrome, Edge, or Firefox (100% offline, zero dependencies).
  * `→` / `Space` / `←` — Navigate slides
  * `N` — Toggle built-in **Speaker Notes**
  * `T` — Toggle **15:00 Live Pacing Timer**
  * `O` — Open **Slide Overview Grid**
  * `F` — Fullscreen mode
  * **Slide 4** has clickable Kubernetes architecture components; **Slide 11** includes a built-in interactive Kubernetes Cluster Simulator (great visual bridge and instant backup!).
* **Option B — Native PowerPoint:** Open `presentation/Kubernetes_Minikube_Presentation.pptx` in Microsoft PowerPoint, Google Slides, or LibreOffice Impress (includes slide transitions and full speaker notes).
  * Need to edit names or text? Update `presentation/build_pptx.py` and re-run `python3 presentation/build_pptx.py`.

### 2. Run Pre-Flight Setup for the Live Demo (15 Minutes Before Class!)
* **Windows (PowerShell):**
  ```powershell
  .\demo\scripts\setup.ps1
  ```
* **Linux / macOS / WSL (Bash):**
  ```bash
  bash demo/scripts/setup.sh
  ```
* Follow `demo/DEMO_GUIDE.md` for the exact 4-minute timed command flow.

### 3. Team Study & Rehearsal Workflow
1. **Everyone** reads `study-guide/FULL_STUDY_GUIDE.md` (especially the **DevOps Pipeline Integration** section).
2. **Each member** practices their timed section from `study-guide/SPEAKER_SCRIPTS.md`.
3. **Quiz each other** for 15 minutes using `study-guide/QA_PREP_BANK.md`.
4. Print or keep `study-guide/CHEAT_SHEET.md` open during Q&A prep.
