#!/usr/bin/env python3
"""
N8N Post-Audit Verification — Kookoo & Co
==========================================
Verifies that all security fixes are correctly applied.

Usage:
  export N8N_API_KEY=your_key_here
  export WEBHOOK_SECRET=kk_your_generated_token
  python3 n8n_verify.py
"""

import os
import sys
import json
import requests
from pathlib import Path

N8N_BASE_URL   = "https://kookooandco.app.n8n.cloud"
N8N_API_KEY    = os.environ.get("N8N_API_KEY", "")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")

WORKFLOWS = {
    "KxauCQPXgHNG8osw":      "Kookoo Odoo AI Agent - Chatbot",
    "P71fPTT3j7WIItR7":      "Kookoo Odoo API Tools - Data Endpoints",
    "IyUZFR2FOO1XXh5O":      "Kookoo Odoo KB - Document Ingestion",
    "WbA2gH0oOJSBvSrq":      "Kookoo Odoo KB - Search",
    "umi4GnrNYmhMVMax":      "Kookoo Odoo Agent - Feedback & Learning",
    "QpN52hqY5F4HPyX_Z4FK4": "Kookoo Odoo Sales Analytics",
    "KMwFuBf5gtzXnXl0":      "Kookoo Odoo Error Monitor",
    "4CihdWw0rltCGmeLKE7RD": "Kookoo Odoo Universal Proxy v2",
}

WEBHOOK_WORKFLOW_IDS = [
    "KxauCQPXgHNG8osw",
    "P71fPTT3j7WIItR7",
    "IyUZFR2FOO1XXh5O",
    "WbA2gH0oOJSBvSrq",
    "umi4GnrNYmhMVMax",
    "QpN52hqY5F4HPyX_Z4FK4",
    "4CihdWw0rltCGmeLKE7RD",
]

# Known webhook paths — update if different in production
WEBHOOK_PATHS = {
    "KxauCQPXgHNG8osw":      "/webhook/odoo-agent",
    "4CihdWw0rltCGmeLKE7RD": "/webhook/odoo-proxy",
}

PASS = "✓ PASS"
FAIL = "✗ FAIL"
WARN = "⚠ WARN"


def _headers():
    return {"X-N8N-API-KEY": N8N_API_KEY, "Accept": "application/json"}


def fetch_workflow(wf_id):
    url = f"{N8N_BASE_URL}/api/v1/workflows/{wf_id}"
    r = requests.get(url, headers=_headers(), timeout=20)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

def check_active_status(wf_id, wf):
    active = wf.get("active", False)
    status = PASS if active else FAIL
    return status, f"active={active}"


def check_auth_check_node(wf_id, wf):
    """Verify Auth Check code node exists immediately after each Webhook node."""
    nodes       = wf.get("nodes", [])
    connections = wf.get("connections", {})

    webhook_nodes = [n for n in nodes if n.get("type") == "n8n-nodes-base.webhook"]
    if not webhook_nodes:
        return WARN, "No webhook nodes found"

    results = []
    for wh in webhook_nodes:
        wh_name = wh["name"]
        conns = connections.get(wh_name, {}).get("main", [[]])
        targets = [c["node"] for c in (conns[0] if conns else [])]
        has_auth = any("Auth Check" in t for t in targets)
        results.append((wh_name, has_auth, targets))

    all_ok = all(r[1] for r in results)
    detail = "; ".join(f"'{r[0]}' → {r[2]}" for r in results)
    return (PASS if all_ok else FAIL), detail


def check_auth_check_code(wf_id, wf):
    """Verify Auth Check node contains WEBHOOK_SECRET check."""
    nodes = wf.get("nodes", [])
    auth_nodes = [n for n in nodes if "Auth Check" in n.get("name", "")]
    if not auth_nodes:
        return FAIL, "Auth Check node not found"
    for n in auth_nodes:
        code = n.get("parameters", {}).get("jsCode", "")
        if "WEBHOOK_SECRET" not in code or "401" not in code:
            return FAIL, f"'{n['name']}' missing WEBHOOK_SECRET or 401 logic"
    return PASS, "WEBHOOK_SECRET check present"


def check_cors(wf_id, wf):
    """Verify no wildcard CORS in webhook nodes."""
    for node in wf.get("nodes", []):
        if node.get("type") != "n8n-nodes-base.webhook":
            continue
        params = node.get("parameters", {})
        for loc_key in ("responseHeaders", "options"):
            section = params.get(loc_key, {})
            if isinstance(section, dict):
                for entry in section.get("entries", []):
                    if (entry.get("name", "").lower() == "access-control-allow-origin"
                            and entry.get("value") == "*"):
                        return FAIL, f"Wildcard CORS still present in '{node['name']}'"
    return PASS, "No wildcard CORS found"


def check_no_esc_function(wf_id, wf):
    """Verify esc() double-escaping removed from Chatbot context nodes."""
    for node in wf.get("nodes", []):
        if node.get("type") != "n8n-nodes-base.code":
            continue
        name = node.get("name", "")
        if "Prepare Odoo Context" not in name and "No Odoo Context" not in name:
            continue
        code = node.get("parameters", {}).get("jsCode", "")
        if "const esc" in code or "JSON.stringify(String(" in code:
            return FAIL, f"esc() still present in '{name}'"
    return PASS, "No esc() double-escaping found"


def check_kwargs_fix(wf_id, wf):
    """Verify Universal Proxy uses pre-serialized odooPayload."""
    for node in wf.get("nodes", []):
        name = node.get("name", "")
        typ  = node.get("type", "")
        if "call odoo api" in name.lower() and typ == "n8n-nodes-base.httpRequest":
            body = node.get("parameters", {}).get("body", "")
            if "odooPayload" in body:
                return PASS, "Call Odoo API uses pre-serialized odooPayload"
            else:
                return FAIL, f"Call Odoo API body: '{body}' — odooPayload not used"
    return WARN, "Call Odoo API node not found"


def check_retry_logic(wf_id, wf):
    """Verify all httpRequest nodes have retryOnFail."""
    http_nodes = [n for n in wf.get("nodes", []) if n.get("type") == "n8n-nodes-base.httpRequest"]
    if not http_nodes:
        return WARN, "No HTTP request nodes"
    missing = [n["name"] for n in http_nodes if n.get("onError") != "retryOnFail"]
    if missing:
        return FAIL, f"Missing retry on: {missing}"
    return PASS, f"{len(http_nodes)} HTTP node(s) all have retryOnFail"


def check_error_monitor_email(wf_id, wf):
    """Verify Error Monitor has emailSend instead of NoOp."""
    for node in wf.get("nodes", []):
        if node.get("type") == "n8n-nodes-base.emailSend":
            return PASS, f"emailSend node present: '{node['name']}'"
    noop_nodes = [n for n in wf.get("nodes", []) if "noOp" in n.get("type", "").lower()]
    if noop_nodes:
        return FAIL, f"Still has NoOp: {[n['name'] for n in noop_nodes]}"
    return WARN, "Neither emailSend nor NoOp found"


def check_multi_model(wf_id, wf):
    """Verify multi-model fan-out nodes exist in Chatbot."""
    node_names = [n.get("name", "") for n in wf.get("nodes", [])]
    has_prepare = any("Prepare Odoo Queries" in n for n in node_names)
    has_merge   = any("Merge Odoo Results"   in n for n in node_names)
    if has_prepare and has_merge:
        return PASS, "Fan-out nodes present (Prepare Queries + Merge Results)"
    missing = []
    if not has_prepare:
        missing.append("Prepare Odoo Queries")
    if not has_merge:
        missing.append("Merge Odoo Results")
    return FAIL, f"Missing: {missing}"


def check_audit_log(wf_id, wf):
    """Verify Audit Log node exists in Universal Proxy."""
    node_names = [n.get("name", "") for n in wf.get("nodes", [])]
    if any("Audit Log" in n for n in node_names):
        return PASS, "Audit Log node present"
    return FAIL, "Audit Log node not found"


# ---------------------------------------------------------------------------
# Webhook live tests
# ---------------------------------------------------------------------------

def test_webhook_401(path):
    """POST to webhook without token — expect 401."""
    url = f"{N8N_BASE_URL}{path}"
    try:
        r = requests.post(url, json={"question": "test"}, timeout=10)
        if r.status_code == 401:
            return PASS, f"Received 401 (correct)"
        elif r.status_code == 404:
            return WARN, "404 — webhook path may differ (check N8N for correct path)"
        else:
            return FAIL, f"Expected 401, got {r.status_code}: {r.text[:200]}"
    except Exception as exc:
        return WARN, f"Request error: {exc}"


def test_webhook_200(path, token):
    """POST to webhook with valid token — expect non-401."""
    if not token:
        return WARN, "WEBHOOK_SECRET not set — skipping authenticated test"
    url = f"{N8N_BASE_URL}{path}"
    try:
        r = requests.post(
            url,
            json={"question": "verification test"},
            headers={"x-api-key": token},
            timeout=15,
        )
        if r.status_code in (200, 202):
            return PASS, f"Authenticated request: {r.status_code}"
        elif r.status_code == 401:
            return FAIL, "Still receiving 401 with valid token"
        else:
            return WARN, f"Status {r.status_code} — may be expected if Odoo not reachable"
    except Exception as exc:
        return WARN, f"Request error: {exc}"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    if not N8N_API_KEY:
        print("ERROR: N8N_API_KEY not set.  export N8N_API_KEY=your_key")
        sys.exit(1)

    print("=" * 70)
    print("N8N Post-Audit Verification — Kookoo & Co")
    print("=" * 70)

    results = {}   # wf_id → list of (check_name, status, detail)

    for wf_id, wf_name in WORKFLOWS.items():
        print(f"\n{'─'*70}")
        print(f"  {wf_name}")
        print(f"  ID: {wf_id}")
        print(f"{'─'*70}")

        try:
            wf = fetch_workflow(wf_id)
        except Exception as exc:
            print(f"  {FAIL} Could not fetch workflow: {exc}")
            continue

        checks = []

        # Active status — all workflows
        s, d = check_active_status(wf_id, wf)
        print(f"  {s}  [Active status] {d}")
        checks.append(("active", s, d))

        # Auth Check — only webhook workflows
        if wf_id in WEBHOOK_WORKFLOW_IDS:
            s, d = check_auth_check_node(wf_id, wf)
            print(f"  {s}  [Auth Check placement] {d}")
            checks.append(("auth_placement", s, d))

            s, d = check_auth_check_code(wf_id, wf)
            print(f"  {s}  [Auth Check code] {d}")
            checks.append(("auth_code", s, d))

        # Retry logic — all workflows
        s, d = check_retry_logic(wf_id, wf)
        print(f"  {s}  [Retry logic] {d}")
        checks.append(("retry", s, d))

        # Workflow-specific checks
        if wf_id == "KxauCQPXgHNG8osw":   # Chatbot
            s, d = check_cors(wf_id, wf)
            print(f"  {s}  [CORS] {d}")
            checks.append(("cors", s, d))

            s, d = check_no_esc_function(wf_id, wf)
            print(f"  {s}  [No esc() escaping] {d}")
            checks.append(("no_esc", s, d))

            s, d = check_multi_model(wf_id, wf)
            print(f"  {s}  [Multi-model query] {d}")
            checks.append(("multi_model", s, d))

        if wf_id == "4CihdWw0rltCGmeLKE7RD":  # Universal Proxy
            s, d = check_kwargs_fix(wf_id, wf)
            print(f"  {s}  [kwargs injection fix] {d}")
            checks.append(("kwargs", s, d))

            s, d = check_audit_log(wf_id, wf)
            print(f"  {s}  [Audit Log] {d}")
            checks.append(("audit_log", s, d))

        if wf_id == "KMwFuBf5gtzXnXl0":  # Error Monitor
            s, d = check_error_monitor_email(wf_id, wf)
            print(f"  {s}  [Error Monitor email] {d}")
            checks.append(("email", s, d))

        results[wf_id] = checks

    # ── Live webhook tests ─────────────────────────────────────────────────────
    print(f"\n{'─'*70}")
    print("  LIVE WEBHOOK TESTS")
    print(f"{'─'*70}")

    for wf_id, path in WEBHOOK_PATHS.items():
        wf_name = WORKFLOWS.get(wf_id, wf_id)
        print(f"\n  [{wf_name}]  path: {path}")

        s, d = test_webhook_401(path)
        print(f"    {s}  [No-token → 401] {d}")

        s, d = test_webhook_200(path, WEBHOOK_SECRET)
        print(f"    {s}  [With token → 2xx] {d}")

    # ── Summary ────────────────────────────────────────────────────────────────
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")

    total_pass = total_fail = total_warn = 0
    for wf_id, checks in results.items():
        wf_name = WORKFLOWS.get(wf_id, wf_id)
        fails = [c for c in checks if FAIL in c[1]]
        warns = [c for c in checks if WARN in c[1]]
        total_pass += len([c for c in checks if PASS in c[1]])
        total_fail += len(fails)
        total_warn += len(warns)

        status = "✓" if not fails else "✗"
        print(f"  {status} {wf_name}")
        for name, s, d in fails:
            print(f"      ✗ {name}: {d}")
        for name, s, d in warns:
            print(f"      ⚠ {name}: {d}")

    print(f"\n  PASS: {total_pass}  FAIL: {total_fail}  WARN: {total_warn}")

    if total_fail == 0:
        print("\n  All critical checks passed!")
    else:
        print(f"\n  {total_fail} check(s) FAILED — review and rerun n8n_audit.py")
        sys.exit(1)


if __name__ == "__main__":
    main()
