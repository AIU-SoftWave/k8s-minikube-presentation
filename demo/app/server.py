#!/usr/bin/env python3
"""
k8s-pulse — Zero-Dependency Kubernetes Live Demo Application
=============================================================
A lightweight, visually compelling web dashboard and JSON API built strictly
with the Python 3.11+ standard library for live Minikube demonstrations.

Demonstrates:
  - Service load balancing across Pod replicas (/api/info with Connection: close)
  - ConfigMap environment injection (APP_MESSAGE, APP_ENV)
  - Zero-downtime Rolling Updates & Rollbacks (v1.0 Blue -> v2.0 Emerald)
  - Readiness & Liveness probes (/healthz)
  - Self-healing container restarts (/crash) & graceful SIGTERM shutdown
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import html
import json
import os
import signal
import socket
import sys
import threading
import time

# ---------------------------------------------------------------------------
# Runtime Configuration (injected via Dockerfile ENV & Kubernetes ConfigMap)
# ---------------------------------------------------------------------------
APP_NAME = "k8s-pulse"
APP_VERSION = os.environ.get("APP_VERSION", "v1.0").strip()
APP_MESSAGE = os.environ.get("APP_MESSAGE", "Running on Kubernetes (Minikube)")
APP_ENV = os.environ.get("APP_ENV", "local-minikube")
PORT = int(os.environ.get("PORT", "8080"))

HOSTNAME = socket.gethostname()
START_TIME = time.monotonic()

_request_lock = threading.Lock()
_request_count = 0
_shutting_down = threading.Event()


def detect_pod_ip() -> str:
    """Resolve the Pod's IP address safely without external dependencies."""
    try:
        ip = socket.gethostbyname(HOSTNAME)
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass

    # Fallback: determine outbound interface IP without sending packets
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


POD_IP = detect_pod_ip()


def increment_request_count() -> int:
    """Thread-safe increment of served application requests."""
    global _request_count
    with _request_lock:
        _request_count += 1
        return _request_count


def get_uptime_sec() -> int:
    """Return whole seconds since the container process started."""
    return int(time.monotonic() - START_TIME)


def build_info_payload(req_count: int) -> dict:
    """Construct the canonical JSON payload returned by GET /api/info."""
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "hostname": HOSTNAME,
        "ip": POD_IP,
        "message": APP_MESSAGE,
        "env": APP_ENV,
        "uptime_sec": get_uptime_sec(),
        "requests": req_count,
    }


def render_dashboard_html(info: dict) -> str:
    """Render the self-contained dark Kubernetes dashboard HTML page."""
    version_lower = info["version"].lower()
    is_v2 = version_lower.startswith("v2")

    if is_v2:
        accent = "#10B981"
        accent_secondary = "#38BDF8"
        accent_rgb = "16, 185, 129"
        badge_text = f'{info["version"]} — Zero-Downtime Rolling Update!'
        banner_html = (
            '<div class="v2-banner">'
            '<span class="pulse-dot"></span>'
            '<span><strong>v2.0 — Zero-Downtime Rolling Update!</strong> '
            'Traffic seamlessly shifted to the new release with zero dropped requests.</span>'
            "</div>"
        )
    else:
        accent = "#326CE5"
        accent_secondary = "#60A5FA"
        accent_rgb = "50, 108, 229"
        badge_text = f'{info["version"]} — Stable Release'
        banner_html = ""

    safe_hostname = html.escape(info["hostname"])
    safe_ip = html.escape(info["ip"])
    safe_version = html.escape(info["version"])
    safe_message = html.escape(info["message"])
    safe_env = html.escape(info["env"])
    safe_badge = html.escape(badge_text)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>k8s-pulse ({safe_version}) — {safe_hostname}</title>
  <style>
    :root {{
      --bg: #0B1120;
      --surface: #111827;
      --surface-2: #1E293B;
      --border: rgba(148, 163, 184, 0.16);
      --text: #F8FAFC;
      --muted: #94A3B8;
      --accent: {accent};
      --accent-2: {accent_secondary};
      --accent-rgb: {accent_rgb};
      --v1-color: #326CE5;
      --v2-color: #10B981;
      --danger: #EF4444;
    }}

    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background-color: var(--bg);
      background-image:
        radial-gradient(circle at 15% 10%, rgba(var(--accent-rgb), 0.18), transparent 40%),
        radial-gradient(circle at 85% 90%, rgba(56, 189, 248, 0.10), transparent 40%);
      color: var(--text);
      min-height: 100vh;
      padding: 24px 20px 48px;
      line-height: 1.5;
    }}

    .container {{
      max-width: 1080px;
      margin: 0 auto;
    }}

    .header {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 20px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
    }}

    .brand {{
      display: flex;
      align-items: center;
      gap: 14px;
    }}

    .logo {{
      width: 48px;
      height: 48px;
      border-radius: 14px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 0 24px rgba(var(--accent-rgb), 0.45);
      flex-shrink: 0;
    }}

    .brand h1 {{
      font-size: 1.65rem;
      font-weight: 800;
      letter-spacing: -0.02em;
    }}

    .brand .subtitle {{
      font-size: 0.88rem;
      color: var(--muted);
    }}

    .header-badges {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }}

    .version-badge {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 16px;
      border-radius: 999px;
      font-weight: 700;
      font-size: 0.92rem;
      background: rgba(var(--accent-rgb), 0.16);
      border: 1px solid rgba(var(--accent-rgb), 0.55);
      color: var(--text);
      box-shadow: 0 0 18px rgba(var(--accent-rgb), 0.28);
    }}

    .env-badge {{
      padding: 7px 13px;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--muted);
      background: var(--surface);
      border: 1px solid var(--border);
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}

    .v2-banner {{
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 14px 18px;
      margin-bottom: 20px;
      border-radius: 14px;
      background: linear-gradient(90deg, rgba(16, 185, 129, 0.20), rgba(56, 189, 248, 0.16));
      border: 1px solid rgba(16, 185, 129, 0.65);
      box-shadow: 0 0 28px rgba(16, 185, 129, 0.25);
      font-size: 0.96rem;
      color: #ECFDF5;
    }}

    .pulse-dot {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 0 0 rgba(var(--accent-rgb), 0.7);
      animation: pulse 1.8s infinite;
      flex-shrink: 0;
    }}

    @keyframes pulse {{
      0% {{ box-shadow: 0 0 0 0 rgba(var(--accent-rgb), 0.75); }}
      70% {{ box-shadow: 0 0 0 10px rgba(var(--accent-rgb), 0); }}
      100% {{ box-shadow: 0 0 0 0 rgba(var(--accent-rgb), 0); }}
    }}

    .config-banner {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--accent);
      border-radius: 12px;
      padding: 14px 18px;
      margin-bottom: 22px;
    }}

    .config-label {{
      font-size: 0.74rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent-2);
      font-weight: 700;
      margin-bottom: 2px;
    }}

    .config-message {{
      font-size: 1.05rem;
      font-weight: 600;
      color: var(--text);
    }}

    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}

    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px 18px;
      transition: border-color 0.2s ease, transform 0.2s ease;
    }}

    .card:hover {{
      border-color: rgba(var(--accent-rgb), 0.5);
    }}

    .card.highlight {{
      background: linear-gradient(180deg, rgba(var(--accent-rgb), 0.12), var(--surface));
      border-color: rgba(var(--accent-rgb), 0.45);
    }}

    .card-label {{
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.07em;
      color: var(--muted);
      font-weight: 600;
      margin-bottom: 8px;
    }}

    .card-value {{
      font-size: 1.25rem;
      font-weight: 700;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      word-break: break-all;
      color: var(--text);
    }}

    .card-sub {{
      margin-top: 6px;
      font-size: 0.78rem;
      color: var(--muted);
    }}

    .panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px 22px;
      margin-bottom: 20px;
    }}

    .panel-header {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 16px;
    }}

    .panel-title {{
      font-size: 1.12rem;
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .panel-desc {{
      font-size: 0.85rem;
      color: var(--muted);
      margin-top: 2px;
    }}

    .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }}

    button {{
      cursor: pointer;
      border: none;
      border-radius: 10px;
      padding: 10px 16px;
      font-size: 0.88rem;
      font-weight: 700;
      transition: transform 0.12s ease, opacity 0.15s ease, box-shadow 0.2s ease;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}

    button:active {{
      transform: scale(0.97);
    }}

    .btn-primary {{
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #FFFFFF;
      box-shadow: 0 4px 16px rgba(var(--accent-rgb), 0.35);
    }}

    .btn-primary.running {{
      background: linear-gradient(135deg, #F59E0B, #EA580C);
      box-shadow: 0 4px 16px rgba(245, 158, 11, 0.35);
    }}

    .btn-secondary {{
      background: var(--surface-2);
      color: var(--text);
      border: 1px solid var(--border);
    }}

    .btn-danger {{
      background: rgba(239, 68, 68, 0.15);
      color: #FCA5A5;
      border: 1px solid rgba(239, 68, 68, 0.45);
    }}

    .btn-danger:hover {{
      background: rgba(239, 68, 68, 0.28);
      color: #FFFFFF;
    }}

    .stats-row {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 10px;
      margin-bottom: 18px;
    }}

    .mini-stat {{
      background: rgba(15, 23, 42, 0.7);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 14px;
    }}

    .mini-stat-label {{
      font-size: 0.72rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
    }}

    .mini-stat-val {{
      font-size: 1.2rem;
      font-weight: 800;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      margin-top: 2px;
    }}

    .version-split {{
      display: none;
      align-items: center;
      gap: 12px;
      padding: 10px 14px;
      margin-bottom: 16px;
      border-radius: 10px;
      background: rgba(16, 185, 129, 0.10);
      border: 1px solid rgba(16, 185, 129, 0.35);
      font-size: 0.86rem;
    }}

    .version-split.visible {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
    }}

    .bars {{
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-height: 76px;
    }}

    .empty-state {{
      text-align: center;
      color: var(--muted);
      padding: 26px 12px;
      border: 1px dashed var(--border);
      border-radius: 12px;
      font-size: 0.9rem;
    }}

    .pod-row {{
      background: rgba(15, 23, 42, 0.65);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px 14px;
      transition: opacity 0.3s ease, border-color 0.2s ease;
    }}

    .pod-row.stale {{
      opacity: 0.45;
    }}

    .pod-row.fresh {{
      border-color: rgba(var(--accent-rgb), 0.55);
    }}

    .pod-meta {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
      font-size: 0.88rem;
    }}

    .pod-name {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}

    .status-dot {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #10B981;
      display: inline-block;
    }}

    .pod-row.stale .status-dot {{
      background: #64748B;
    }}

    .tag {{
      font-size: 0.74rem;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}

    .tag-v1 {{
      background: rgba(50, 108, 229, 0.22);
      color: #93C5FD;
      border: 1px solid rgba(50, 108, 229, 0.5);
    }}

    .tag-v2 {{
      background: rgba(16, 185, 129, 0.22);
      color: #6EE7B7;
      border: 1px solid rgba(16, 185, 129, 0.5);
    }}

    .bar-track {{
      width: 100%;
      height: 12px;
      background: #0F172A;
      border-radius: 999px;
      overflow: hidden;
    }}

    .bar-fill {{
      height: 100%;
      border-radius: 999px;
      transition: width 0.35s ease;
    }}

    .bar-v1 {{
      background: linear-gradient(90deg, #326CE5, #60A5FA);
    }}

    .bar-v2 {{
      background: linear-gradient(90deg, #10B981, #38BDF8);
    }}

    .log-box {{
      margin-top: 16px;
      background: #070B14;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 0.78rem;
      color: #CBD5E1;
      max-height: 145px;
      overflow-y: auto;
    }}

    .log-line {{
      display: flex;
      gap: 10px;
      padding: 2px 0;
      border-bottom: 1px solid rgba(148, 163, 184, 0.06);
    }}

    .log-line:last-child {{
      border-bottom: none;
    }}

    .log-ok {{ color: #34D399; }}
    .log-err {{ color: #F87171; }}
    .log-time {{ color: #64748B; }}

    .danger-zone {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      background: rgba(239, 68, 68, 0.06);
      border: 1px solid rgba(239, 68, 68, 0.25);
      border-radius: 14px;
      padding: 16px 20px;
    }}

    .crash-status {{
      margin-top: 10px;
      font-size: 0.85rem;
      color: #FCA5A5;
      display: none;
    }}

    .footer {{
      margin-top: 22px;
      text-align: center;
      font-size: 0.8rem;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <div class="container">
    <header class="header">
      <div class="brand">
        <div class="logo" aria-hidden="true">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <polygon points="12 2 20.5 6.8 20.5 17.2 12 22 3.5 17.2 3.5 6.8 12 2"></polygon>
            <circle cx="12" cy="12" r="3"></circle>
            <line x1="12" y1="2" x2="12" y2="9"></line>
            <line x1="20.5" y1="17.2" x2="14.6" y2="13.5"></line>
            <line x1="3.5" y1="17.2" x2="9.4" y2="13.5"></line>
          </svg>
        </div>
        <div>
          <h1>k8s-pulse</h1>
          <div class="subtitle">Kubernetes Live Cluster Telemetry &amp; Load-Balancer Visualizer</div>
        </div>
      </div>
      <div class="header-badges">
        <span class="version-badge">
          <span class="pulse-dot"></span>
          <span>{safe_badge}</span>
        </span>
        <span class="env-badge">ENV: {safe_env}</span>
      </div>
    </header>

    {banner_html}

    <section class="config-banner">
      <div>
        <div class="config-label">ConfigMap Message (k8s-pulse-config)</div>
        <div class="config-message" id="cfg-message">{safe_message}</div>
      </div>
      <button class="btn-secondary" onclick="window.location.reload()" title="Reload page from Kubernetes Service">
        &#x21bb; Refresh Page
      </button>
    </section>

    <section class="grid" aria-label="Pod Telemetry">
      <div class="card highlight">
        <div class="card-label">Pod Hostname</div>
        <div class="card-value" id="pod-hostname">{safe_hostname}</div>
        <div class="card-sub">Served this HTML response</div>
      </div>
      <div class="card">
        <div class="card-label">Pod IP Address</div>
        <div class="card-value" id="pod-ip">{safe_ip}</div>
        <div class="card-sub">Cluster-internal Pod CIDR</div>
      </div>
      <div class="card">
        <div class="card-label">App Version</div>
        <div class="card-value" id="pod-version">{safe_version}</div>
        <div class="card-sub">Container image release tag</div>
      </div>
      <div class="card">
        <div class="card-label">Pod Uptime &amp; Requests</div>
        <div class="card-value"><span id="pod-uptime">{info["uptime_sec"]}</span>s &middot; #<span id="pod-reqs">{info["requests"]}</span></div>
        <div class="card-sub">Process uptime &amp; local hits</div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-header">
        <div>
          <div class="panel-title">
            <span>Interactive Live Load-Balancer Visualizer</span>
          </div>
          <div class="panel-desc">
            Polls <code>GET /api/info</code> at 2 req/sec (<code>Connection: close</code>) to expose kube-proxy round-robin distribution &amp; live rolling updates.
          </div>
        </div>
        <div class="controls">
          <button id="toggle-traffic-btn" class="btn-primary" onclick="toggleTraffic()">
            &#9654; Start Live Traffic (2 req/sec)
          </button>
          <button class="btn-secondary" onclick="resetTraffic()">
            Reset Stats
          </button>
        </div>
      </div>

      <div class="stats-row">
        <div class="mini-stat">
          <div class="mini-stat-label">Total Requests</div>
          <div class="mini-stat-val" id="stat-total">0</div>
        </div>
        <div class="mini-stat">
          <div class="mini-stat-label">Active Pods Seen</div>
          <div class="mini-stat-val" id="stat-pods">0</div>
        </div>
        <div class="mini-stat">
          <div class="mini-stat-label">Latest Version</div>
          <div class="mini-stat-val" id="stat-latest-ver">{safe_version}</div>
        </div>
        <div class="mini-stat">
          <div class="mini-stat-label">Dropped Requests</div>
          <div class="mini-stat-val" id="stat-errors" style="color: #34D399;">0</div>
        </div>
      </div>

      <div id="version-split" class="version-split">
        <span id="version-split-text"></span>
        <button class="btn-secondary" style="padding: 6px 12px; font-size: 0.8rem;" onclick="window.location.reload()">
          Reload to Switch UI Theme
        </button>
      </div>

      <div id="pod-bars" class="bars">
        <div class="empty-state">
          Click <strong>"Start Live Traffic (2 req/sec)"</strong> to watch Kubernetes distribute requests across all running Pods in real time.
        </div>
      </div>

      <div id="traffic-log" class="log-box" aria-live="polite">
        <div class="log-line"><span class="log-time">[ready]</span><span>Idle — waiting to send traffic to /api/info</span></div>
      </div>
    </section>

    <section class="danger-zone">
      <div>
        <div style="font-weight: 700; color: #FECACA; margin-bottom: 2px;">Self-Healing Chaos Trigger</div>
        <div style="font-size: 0.84rem; color: var(--muted);">
          Crash one live container via <code>POST /crash</code> (exit code 1) and watch Kubernetes automatically restart it.
        </div>
        <div id="crash-status" class="crash-status"></div>
      </div>
      <button class="btn-danger" onclick="triggerCrash()">
        &#9889; Simulate Pod Crash (/crash)
      </button>
    </section>

    <footer class="footer">
      k8s-pulse &bull; Zero-Dependency Python 3.11+ &bull; Advanced Software Engineering Kubernetes (Minikube) Demo
    </footer>
  </div>

  <script>
    const INITIAL_VERSION = {json.dumps(info["version"])};
    let timerId = null;
    let totalRequests = 0;
    let errorCount = 0;
    let versionCounts = {{}};
    let pods = {{}};
    let lastRespondingPod = null;
    const logs = [];

    function isV2Version(ver) {{
      return String(ver || "").toLowerCase().startsWith("v2");
    }}

    function formatTime() {{
      const now = new Date();
      return now.toTimeString().split(" ")[0];
    }}

    function pushLog(ok, text) {{
      logs.unshift({{ ok, text, time: formatTime() }});
      if (logs.length > 10) logs.pop();
      const box = document.getElementById("traffic-log");
      box.innerHTML = logs.map(item => `
        <div class="log-line">
          <span class="log-time">[${{item.time}}]</span>
          <span class="${{item.ok ? "log-ok" : "log-err"}}">${{item.text}}</span>
        </div>
      `).join("");
    }}

    function renderVisualizer() {{
      const now = Date.now();
      const podList = Object.values(pods).sort((a, b) => b.hits - a.hits);
      const activeCount = podList.filter(p => (now - p.lastSeen) < 8000).length;

      document.getElementById("stat-total").textContent = String(totalRequests);
      document.getElementById("stat-pods").textContent = String(activeCount);

      const errEl = document.getElementById("stat-errors");
      errEl.textContent = String(errorCount);
      errEl.style.color = errorCount === 0 ? "#34D399" : "#F87171";

      // Detect rolling update / new version traffic
      const splitBox = document.getElementById("version-split");
      const splitText = document.getElementById("version-split-text");
      const versionsSeen = Object.keys(versionCounts);
      const sawDifferentVersion = versionsSeen.some(v => v !== INITIAL_VERSION);

      if (sawDifferentVersion || versionsSeen.length > 1) {{
        const summary = versionsSeen
          .map(v => `${{v}}: ${{versionCounts[v]}} reqs`)
          .join("  |  ");
        splitText.innerHTML = `<strong>Rolling Update Detected!</strong> Live traffic breakdown &rarr; ${{summary}}`;
        splitBox.classList.add("visible");
      }} else {{
        splitBox.classList.remove("visible");
      }}

      const barsEl = document.getElementById("pod-bars");
      if (podList.length === 0) {{
        barsEl.innerHTML = `<div class="empty-state">Click <strong>"Start Live Traffic (2 req/sec)"</strong> to watch Kubernetes distribute requests across all running Pods in real time.</div>`;
        return;
      }}

      barsEl.innerHTML = podList.map(pod => {{
        const pct = totalRequests > 0 ? ((pod.hits / totalRequests) * 100) : 0;
        const stale = (now - pod.lastSeen) >= 8000;
        const fresh = pod.hostname === lastRespondingPod;
        const v2 = isV2Version(pod.version);
        const tagClass = v2 ? "tag-v2" : "tag-v1";
        const barClass = v2 ? "bar-v2" : "bar-v1";
        const staleLabel = stale ? " &middot; idle/terminated" : "";

        return `
          <div class="pod-row ${{stale ? "stale" : ""}} ${{fresh ? "fresh" : ""}}">
            <div class="pod-meta">
              <span class="pod-name">
                <span class="status-dot"></span>
                <span>${{pod.hostname}}</span>
                <span class="tag ${{tagClass}}">${{pod.version}}</span>
                <span style="color: var(--muted); font-weight: 400; font-size: 0.78rem;">${{pod.ip}}${{staleLabel}}</span>
              </span>
              <span style="font-family: ui-monospace, monospace; font-weight: 700;">
                ${{pod.hits}} hits (${{pct.toFixed(1)}}%)
              </span>
            </div>
            <div class="bar-track">
              <div class="bar-fill ${{barClass}}" style="width: ${{Math.max(pct, 2).toFixed(1)}}%;"></div>
            </div>
          </div>
        `;
      }}).join("");
    }}

    async function sendProbe() {{
      try {{
        const res = await fetch("/api/info?t=" + Date.now(), {{
          cache: "no-store",
          headers: {{ "Cache-Control": "no-cache" }}
        }});
        if (!res.ok) {{
          throw new Error("HTTP " + res.status);
        }}
        const data = await res.json();
        totalRequests += 1;
        lastRespondingPod = data.hostname;
        versionCounts[data.version] = (versionCounts[data.version] || 0) + 1;

        if (!pods[data.hostname]) {{
          pods[data.hostname] = {{
            hostname: data.hostname,
            ip: data.ip,
            version: data.version,
            hits: 0,
            lastSeen: Date.now()
          }};
        }}
        pods[data.hostname].hits += 1;
        pods[data.hostname].version = data.version;
        pods[data.hostname].ip = data.ip;
        pods[data.hostname].lastSeen = Date.now();

        document.getElementById("stat-latest-ver").textContent = data.version;
        document.getElementById("cfg-message").textContent = data.message;
        pushLog(true, `200 OK -> ${{data.hostname}} (${{data.version}}, IP ${{data.ip}}, pod #${{data.requests}})`);
      }} catch (err) {{
        errorCount += 1;
        pushLog(false, `ERR -> ${{err.message}}`);
      }}
      renderVisualizer();
    }}

    function toggleTraffic() {{
      const btn = document.getElementById("toggle-traffic-btn");
      if (timerId !== null) {{
        clearInterval(timerId);
        timerId = null;
        btn.classList.remove("running");
        btn.innerHTML = "&#9654; Start Live Traffic (2 req/sec)";
      }} else {{
        sendProbe();
        timerId = setInterval(sendProbe, 500);
        btn.classList.add("running");
        btn.innerHTML = "&#9724; Stop Live Traffic";
      }}
    }}

    function resetTraffic() {{
      totalRequests = 0;
      errorCount = 0;
      versionCounts = {{}};
      pods = {{}};
      lastRespondingPod = null;
      logs.length = 0;
      document.getElementById("traffic-log").innerHTML =
        '<div class="log-line"><span class="log-time">[reset]</span><span>Counters cleared — ready for new traffic</span></div>';
      renderVisualizer();
    }}

    async function triggerCrash() {{
      const ok = window.confirm(
        "Crash one live k8s-pulse Pod container?\\n\\nKubernetes will detect the non-zero exit code and automatically restart it!"
      );
      if (!ok) return;

      const statusEl = document.getElementById("crash-status");
      statusEl.style.display = "block";
      statusEl.textContent = "Sending /crash signal to cluster...";

      try {{
        const res = await fetch("/crash", {{ method: "POST", cache: "no-store" }});
        const data = await res.json().catch(() => ({{}}));
        const crashedHost = data.hostname || "target pod";
        statusEl.textContent =
          `Pod "${{crashedHost}}" crashed with HTTP ${{res.status}} (exit code 1). Run "kubectl get pods" to watch Kubernetes self-heal!`;
        pushLog(false, `CRASH TRIGGERED -> ${{crashedHost}} exited (Kubernetes restarting container)`);
      }} catch (err) {{
        statusEl.textContent = `Crash triggered (connection terminated immediately by dying container).`;
        pushLog(false, `CRASH TRIGGERED -> container exited immediately`);
      }}
    }}
  </script>
</body>
</html>
"""


class PulseRequestHandler(BaseHTTPRequestHandler):
    """HTTP/1.1 handler for k8s-pulse with connection-close load-balancing support."""

    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        """Emit clean single-line logs to stdout for `kubectl logs`."""
        ts = time.strftime("%H:%M:%S")
        sys.stdout.write(f"[{ts}] [{HOSTNAME}] [{APP_VERSION}] {format % args}\n")
        sys.stdout.flush()

    def _send_bytes(
        self,
        status_code: int,
        content_type: str,
        body: bytes,
        force_close: bool = True,
    ) -> None:
        """
        Send an HTTP response with explicit Content-Length and no-cache headers.

        WHY `Connection: close` MATTERS FOR KUBERNETES DEMOS:
        Browsers use HTTP/1.1 Keep-Alive by default, reusing one TCP socket.
        Because Kubernetes kube-proxy load-balances at Layer 4 (per TCP
        connection), Keep-Alive would pin all browser requests to a single Pod!
        Sending `Connection: close` forces each request onto a fresh TCP
        connection so kube-proxy visibly round-robins across every Pod replica.
        """
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        if force_close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if body:
            self.wfile.write(body)
            self.wfile.flush()

    def _handle_crash(self) -> None:
        """Respond 500 and terminate the container with exit code 1 after 100ms."""
        payload = {
            "status": "crashing",
            "app": APP_NAME,
            "version": APP_VERSION,
            "hostname": HOSTNAME,
            "message": "Simulating fatal process crash — Kubernetes will self-heal!",
        }
        body = json.dumps(payload, indent=2).encode("utf-8")
        self._send_bytes(500, "application/json; charset=utf-8", body, force_close=True)

        def _exit_soon() -> None:
            time.sleep(0.1)
            sys.stderr.write(
                f"[{HOSTNAME}] Simulated crash triggered via /crash — exiting with code 1\n"
            )
            sys.stderr.flush()
            os._exit(1)

        threading.Thread(target=_exit_soon, daemon=True).start()

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/":
            req_num = increment_request_count()
            info = build_info_payload(req_num)
            page = render_dashboard_html(info).encode("utf-8")
            self._send_bytes(200, "text/html; charset=utf-8", page, force_close=True)
            return

        if path == "/api/info":
            req_num = increment_request_count()
            payload = build_info_payload(req_num)
            body = json.dumps(payload).encode("utf-8")
            self._send_bytes(200, "application/json; charset=utf-8", body, force_close=True)
            return

        if path == "/healthz":
            if _shutting_down.is_set():
                body = json.dumps({"status": "shutting_down"}).encode("utf-8")
                self._send_bytes(503, "application/json; charset=utf-8", body, force_close=True)
            else:
                body = json.dumps({"status": "healthy"}).encode("utf-8")
                self._send_bytes(200, "application/json; charset=utf-8", body, force_close=True)
            return

        if path == "/crash":
            self._handle_crash()
            return

        if path == "/favicon.ico":
            self._send_bytes(204, "image/x-icon", b"", force_close=True)
            return

        body = json.dumps({"error": "Not Found", "path": path}).encode("utf-8")
        self._send_bytes(404, "application/json; charset=utf-8", body, force_close=True)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/crash":
            self._handle_crash()
            return

        body = json.dumps({"error": "Method Not Allowed", "path": path}).encode("utf-8")
        self._send_bytes(405, "application/json; charset=utf-8", body, force_close=True)


def run_server() -> None:
    """Start the multi-threaded HTTP server with graceful SIGTERM shutdown."""
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer(("0.0.0.0", PORT), PulseRequestHandler)

    def handle_shutdown(signum, _frame) -> None:
        sig_name = signal.Signals(signum).name
        if _shutting_down.is_set():
            return
        _shutting_down.set()
        sys.stdout.write(
            f"[{HOSTNAME}] Received {sig_name} — draining in-flight requests for zero-downtime shutdown...\n"
        )
        sys.stdout.flush()
        # server.shutdown() must run on a separate thread from serve_forever()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    sys.stdout.write(
        f"[{HOSTNAME}] Starting {APP_NAME} {APP_VERSION} on 0.0.0.0:{PORT} "
        f"(IP={POD_IP}, ENV={APP_ENV})\n"
    )
    sys.stdout.flush()

    try:
        server.serve_forever()
    finally:
        server.server_close()
        sys.stdout.write(f"[{HOSTNAME}] {APP_NAME} stopped cleanly.\n")
        sys.stdout.flush()


if __name__ == "__main__":
    run_server()
