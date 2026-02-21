#!/usr/bin/env python3
"""
N8N Security Audit & Remediation — Kookoo & Co
================================================
Implements all 8 tasks from the security audit:

  PASUL 0  - Backup all 8 workflows
  TASK 1   - Add Auth Check node to 7 webhook workflows
  TASK 2   - Fix CORS wildcard on Chatbot
  TASK 3   - Fix multi-model query in Chatbot
  TASK 4   - Fix kwargs JSON injection in Universal Proxy
  TASK 5   - Add retry logic to all HTTP nodes
  TASK 6   - Fix Error Monitor (replace NoOp with email)
  TASK 7   - Fix double-escaping in Chatbot context nodes
  TASK 8   - Add audit log to Universal Proxy

Usage:
  export N8N_API_KEY=your_key_here
  python3 n8n_audit.py [--task TASK] [--dry-run]

  --task   : Run only a specific task (0-8). Default: all.
  --dry-run: Fetch and display changes without pushing to N8N.
"""

import os
import re
import sys
import json
import time
import secrets
import string
import argparse
import logging
from copy import deepcopy
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("Missing dependency: pip install requests")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
N8N_BASE_URL = "https://kookooandco.app.n8n.cloud"
N8N_API_KEY  = os.environ.get("N8N_API_KEY", "")

BACKUP_DIR   = Path("./workflow_backups")
MODIFIED_DIR = Path("./workflow_modified")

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

# Workflows that expose a public Webhook (need Auth Check — Task 1)
WEBHOOK_WORKFLOW_IDS = [
    "KxauCQPXgHNG8osw",
    "P71fPTT3j7WIItR7",
    "IyUZFR2FOO1XXh5O",
    "WbA2gH0oOJSBvSrq",
    "umi4GnrNYmhMVMax",
    "QpN52hqY5F4HPyX_Z4FK4",
    "4CihdWw0rltCGmeLKE7RD",
]

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("n8n_audit")

# ---------------------------------------------------------------------------
# N8N API helpers
# ---------------------------------------------------------------------------
def _headers():
    return {
        "X-N8N-API-KEY": N8N_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def api_get(path: str) -> dict:
    url = f"{N8N_BASE_URL}{path}"
    resp = requests.get(url, headers=_headers(), timeout=30)
    resp.raise_for_status()
    return resp.json()


def api_put(path: str, payload: dict) -> dict:
    url = f"{N8N_BASE_URL}{path}"
    resp = requests.put(url, headers=_headers(), json=payload, timeout=30)
    if not resp.ok:
        log.error("PUT %s → %s: %s", path, resp.status_code, resp.text[:800])
    resp.raise_for_status()
    return resp.json()


def api_post(path: str, payload: dict) -> dict:
    url = f"{N8N_BASE_URL}{path}"
    resp = requests.post(url, headers=_headers(), json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fetch_workflow(wf_id: str) -> dict:
    return api_get(f"/api/v1/workflows/{wf_id}")


def push_workflow(wf_id: str, wf_data: dict) -> dict:
    return api_put(f"/api/v1/workflows/{wf_id}", wf_data)


# ---------------------------------------------------------------------------
# Node / connection utilities
# ---------------------------------------------------------------------------
def _new_node_id() -> str:
    """Generate a 16-char alphanumeric node ID (N8N style)."""
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(16))


def _find_nodes(nodes: list, node_type: str = None, name_contains: str = None) -> list:
    result = []
    for n in nodes:
        if node_type and n.get("type") != node_type:
            continue
        if name_contains and name_contains.lower() not in n.get("name", "").lower():
            continue
        result.append(n)
    return result


def _connections_from(connections: dict, source_name: str) -> list:
    """Return list of target node dicts that source_name connects to (main[0])."""
    src = connections.get(source_name, {})
    main = src.get("main", [[]])
    if main and main[0]:
        return list(main[0])   # [{"node": "...", "type": "main", "index": 0}, ...]
    return []


def _insert_node_after(wf: dict, after_name: str, new_node: dict) -> dict:
    """
    Insert new_node immediately after after_name in connections.
    Reconnects: after_name → new_node → [original targets of after_name]
    Returns modified wf (deep-copied).
    """
    wf = deepcopy(wf)
    nodes       = wf.setdefault("nodes", [])
    connections = wf.setdefault("connections", {})

    # Original targets of after_name
    original_targets = _connections_from(connections, after_name)

    # Place new node between after_name and its original targets
    nodes.append(new_node)

    # after_name → new_node
    connections[after_name] = {
        "main": [[{"node": new_node["name"], "type": "main", "index": 0}]]
    }

    # new_node → original targets
    if original_targets:
        connections[new_node["name"]] = {"main": [original_targets]}
    else:
        connections[new_node["name"]] = {"main": [[]]}

    wf["nodes"]       = nodes
    wf["connections"] = connections
    return wf


# ---------------------------------------------------------------------------
# PASUL 0 — Backup
# ---------------------------------------------------------------------------
def step0_backup() -> dict:
    """Fetch and save all workflows.  Returns {wf_id: wf_data}."""
    log.info("=" * 60)
    log.info("PASUL 0: BACKUP")
    log.info("=" * 60)

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backed_up = {}

    for wf_id, wf_name in WORKFLOWS.items():
        log.info("  Fetching %-55s %s", wf_name, wf_id)
        try:
            wf_data = fetch_workflow(wf_id)
            path = BACKUP_DIR / f"workflow_backup_{wf_id}.json"
            path.write_text(json.dumps(wf_data, indent=2, ensure_ascii=False))
            backed_up[wf_id] = wf_data
            log.info("    ✓ Saved → %s", path)
        except Exception as exc:
            log.error("    ✗ %s: %s", wf_id, exc)

    log.info("")
    log.info("Backup complete: %d/%d workflows", len(backed_up), len(WORKFLOWS))
    return backed_up


def load_backups() -> dict:
    """Load workflows from local backup files (no API call)."""
    workflows = {}
    for wf_id in WORKFLOWS:
        path = BACKUP_DIR / f"workflow_backup_{wf_id}.json"
        if path.exists():
            workflows[wf_id] = json.loads(path.read_text())
        else:
            log.warning("Backup missing for %s — run step0 first", wf_id)
    return workflows


# ---------------------------------------------------------------------------
# TASK 1 — Auth Check node on every Webhook workflow
# ---------------------------------------------------------------------------
AUTH_CHECK_CODE = """\
// AUTH CHECK — primul nod după Webhook
const headers = $input.first().json.headers || {};
const body    = $input.first().json.body    || {};

const token = headers['x-api-key']
  || headers['authorization']?.replace('Bearer ', '')
  || body.api_key;

const validToken = $vars.WEBHOOK_SECRET;

if (!validToken) {
  throw new Error('WEBHOOK_SECRET not configured in N8N Variables');
}

if (!token || token !== validToken) {
  const response = {
    statusCode: 401,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ error: 'Unauthorized', message: 'Invalid or missing API key' }),
  };
  throw new Error('401 Unauthorized');
}

// Token valid — continuă cu datele originale
return $input.all();
"""


def task1_add_auth_check(wf_id: str, wf: dict) -> dict:
    """Insert Auth Check code node immediately after every Webhook node."""
    log.info("  Processing: %s", wf.get("name", wf_id))
    nodes       = wf.get("nodes", [])
    connections = wf.get("connections", {})
    webhook_nodes = _find_nodes(nodes, node_type="n8n-nodes-base.webhook")

    if not webhook_nodes:
        log.info("    ! No Webhook nodes — skipping")
        return wf

    for wh in webhook_nodes:
        wh_name = wh["name"]
        # Check if Auth Check already directly follows this webhook
        targets = _connections_from(connections, wh_name)
        if any("Auth Check" in t.get("node", "") for t in targets):
            log.info("    ! Auth Check already present after '%s' — skipping", wh_name)
            continue

        pos_x = wh.get("position", [0, 0])[0]
        pos_y = wh.get("position", [0, 0])[1]

        auth_node = {
            "id":          _new_node_id(),
            "name":        "Auth Check",
            "type":        "n8n-nodes-base.code",
            "typeVersion": 2,
            "position":    [pos_x + 220, pos_y],
            "parameters":  {
                "jsCode": AUTH_CHECK_CODE,
                "mode":   "runOnceForAllItems",
            },
        }

        wf = _insert_node_after(wf, wh_name, auth_node)
        nodes       = wf["nodes"]
        connections = wf["connections"]

        after_targets = [t["node"] for t in _connections_from(connections, "Auth Check")]
        log.info("    ✓ Inserted Auth Check: '%s' → Auth Check → %s", wh_name, after_targets)

    return wf


def task1_create_webhook_secret() -> str:
    """Create WEBHOOK_SECRET variable in N8N.  Returns the generated token."""
    token = "kk_" + secrets.token_urlsafe(32)[:29]

    log.info("  Creating WEBHOOK_SECRET variable …")
    try:
        api_post("/api/v1/variables", {"key": "WEBHOOK_SECRET", "value": token, "type": "string"})
        log.info("    ✓ Variable created")
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 409:
            log.warning("    ! Variable WEBHOOK_SECRET already exists — update manually if needed")
        else:
            log.error("    ✗ Could not create variable: %s", exc)

    log.info("")
    log.info("  ╔══════════════════════════════════════════════════════╗")
    log.info("  ║  WEBHOOK_SECRET = %-34s ║", token)
    log.info("  ╚══════════════════════════════════════════════════════╝")
    log.info("  Configure this token in all client applications!")
    return token


# ---------------------------------------------------------------------------
# TASK 2 — Fix CORS wildcard on Chatbot
# ---------------------------------------------------------------------------
def task2_fix_cors(wf: dict) -> dict:
    """Replace Access-Control-Allow-Origin: * with https://kookooandco.ro"""
    log.info("  Processing: %s", wf.get("name"))
    fixed = False

    for node in wf.get("nodes", []):
        if node.get("type") != "n8n-nodes-base.webhook":
            continue

        params = node.get("parameters", {})

        # Try multiple locations where N8N stores response headers
        for loc_key in ("responseHeaders", "options"):
            section = params.get(loc_key, {})
            if isinstance(section, dict):
                entries = section.get("entries", [])
                for entry in entries:
                    if (entry.get("name", "").lower() == "access-control-allow-origin"
                            and entry.get("value") == "*"):
                        entry["value"] = "https://kookooandco.ro"
                        fixed = True
                        log.info("    ✓ '%s' — CORS fixed: * → https://kookooandco.ro", node["name"])

    if not fixed:
        log.info("    ! No wildcard CORS header found (may be nested differently — verify manually)")

    return wf


# ---------------------------------------------------------------------------
# TASK 3 — Fix multi-model query in Chatbot
# ---------------------------------------------------------------------------
PREPARE_QUERIES_CODE = """\
// Prepare Odoo Queries — fan-out pentru toate modelele clasificate
const data   = $input.first().json;
const models = data.odooModels || [];

if (models.length === 0) {
  // Returnează un singur item cu rezultate goale — Merge le va colecta
  return [{ json: { ...data, odooResults: [], model: '__none__' } }];
}

// Returnează câte un item pentru fiecare model → HTTP Request rulează de N ori
return models.map(model => ({
  json: {
    ...data,
    model,
    url:     ($vars.ODOO_URL || '') + '/jsonrpc',
    payload: JSON.stringify({
      jsonrpc: '2.0',
      method:  'call',
      params: {
        service: 'object',
        method:  'execute_kw',
        args: [
          $vars.ODOO_DB,
          parseInt($vars.ODOO_UID),
          $vars.ODOO_API_KEY,
          model,
          'search_read',
          [[]],
          { fields: [], limit: 5, order: 'create_date desc' },
        ],
      },
      id: Date.now(),
    }),
  },
}));
"""

MERGE_RESULTS_CODE = """\
// Merge Odoo Results — agregă răspunsurile de la toate modelele
const allItems = $input.all();

// Combina rezultatele tuturor modelelor într-un singur array
const combined = allItems.flatMap(item => {
  const result = item.json.result || item.json || [];
  return Array.isArray(result) ? result : [result];
});

// Preia metadata din primul item (question, sessionId, etc.)
const meta = allItems[0]?.json || {};

return [{
  json: {
    ...meta,
    odooResults: combined,
    modelsQueried: allItems.map(i => i.json.model).filter(Boolean),
  },
}];
"""


def task3_fix_multi_model(wf: dict) -> dict:
    """
    Replace 'Query Odoo API' (single-model) with:
      Prepare Queries (Code) → HTTP Request (per model) → Merge Results (Code)
    The Merge Results output feeds into the original next node of Query Odoo API.
    """
    log.info("  Processing: %s", wf.get("name"))

    nodes       = wf.get("nodes", [])
    connections = wf.get("connections", {})

    # Find the old single-model node (httpRequest or code named "Query Odoo API")
    query_node = None
    for n in nodes:
        if "query odoo api" in n.get("name", "").lower():
            query_node = n
            break

    if not query_node:
        log.info("    ! 'Query Odoo API' node not found — skipping")
        return wf

    old_name = query_node["name"]
    pos_x    = query_node.get("position", [300, 300])[0]
    pos_y    = query_node.get("position", [300, 300])[1]

    # Who connects TO the old query node?
    predecessor_name = None
    for src_name, conns in connections.items():
        for conn_list in conns.get("main", []):
            for conn in conn_list:
                if conn.get("node") == old_name:
                    predecessor_name = src_name
                    break

    # What did the old query node connect TO?
    original_targets = _connections_from(connections, old_name)

    # Build 3 replacement nodes
    prepare_id = _new_node_id()
    http_id    = _new_node_id()
    merge_id   = _new_node_id()

    prepare_node = {
        "id":          prepare_id,
        "name":        "Prepare Odoo Queries",
        "type":        "n8n-nodes-base.code",
        "typeVersion": 2,
        "position":    [pos_x, pos_y],
        "parameters":  {"jsCode": PREPARE_QUERIES_CODE, "mode": "runOnceForAllItems"},
    }

    http_node = {
        "id":          http_id,
        "name":        "Query Odoo Models",
        "type":        "n8n-nodes-base.httpRequest",
        "typeVersion": 4,
        "position":    [pos_x + 220, pos_y],
        "onError":     "retryOnFail",
        "maxTries":    3,
        "waitBetweenTries": 2000,
        "parameters":  {
            "method":      "POST",
            "url":         "={{ $json.url }}",
            "sendBody":    True,
            "specifyBody": "string",
            "body":        "={{ $json.payload }}",
            "sendHeaders": True,
            "headerParameters": {
                "parameters": [{"name": "Content-Type", "value": "application/json"}]
            },
        },
    }

    merge_node = {
        "id":          merge_id,
        "name":        "Merge Odoo Results",
        "type":        "n8n-nodes-base.code",
        "typeVersion": 2,
        "position":    [pos_x + 440, pos_y],
        "parameters":  {"jsCode": MERGE_RESULTS_CODE, "mode": "runOnceForAllItems"},
    }

    # Remove old query node
    nodes = [n for n in nodes if n["name"] != old_name]

    # Remove old connections from/to old query node
    connections.pop(old_name, None)
    for src_name, conns in connections.items():
        for conn_list in conns.get("main", []):
            for conn in conn_list:
                if conn.get("node") == old_name:
                    conn["node"] = "Prepare Odoo Queries"

    # Add new nodes
    nodes.extend([prepare_node, http_node, merge_node])

    # Wire: Prepare Queries → Query Odoo Models → Merge Odoo Results → [original targets]
    connections["Prepare Odoo Queries"] = {
        "main": [[{"node": "Query Odoo Models", "type": "main", "index": 0}]]
    }
    connections["Query Odoo Models"] = {
        "main": [[{"node": "Merge Odoo Results", "type": "main", "index": 0}]]
    }
    if original_targets:
        connections["Merge Odoo Results"] = {"main": [original_targets]}
    else:
        connections["Merge Odoo Results"] = {"main": [[]]}

    wf["nodes"]       = nodes
    wf["connections"] = connections

    log.info("    ✓ Replaced '%s' with fan-out pipeline:", old_name)
    log.info("      Prepare Odoo Queries → Query Odoo Models (HTTP) → Merge Odoo Results")
    if predecessor_name:
        log.info("      Predecessor: '%s'", predecessor_name)

    return wf


# ---------------------------------------------------------------------------
# TASK 4 — Fix kwargs JSON injection in Universal Proxy
# ---------------------------------------------------------------------------
SAFE_PAYLOAD_SUFFIX = """
// ── SAFE PAYLOAD CONSTRUCTION (audit fix) ──────────────────────────────────
// Construieste payload-ul Odoo cu JSON.stringify garantat valid.
// 'model', 'method', 'args', 'kwargs' trebuie definite mai sus în acest nod.

const odooPayload = {
  jsonrpc: '2.0',
  method:  'call',
  params: {
    service: 'object',
    method:  'execute_kw',
    args: [
      $vars.ODOO_DB,
      parseInt($vars.ODOO_UID),
      $vars.ODOO_API_KEY,
      model,
      method,
      args,
      ...(Object.keys(kwargs || {}).length > 0 ? [kwargs] : []),
    ],
  },
  id: Date.now(),
};

return [{
  json: {
    model,
    method,
    args,
    kwargs,
    odooPayload: JSON.stringify(odooPayload),  // pre-serializat, fără interpolare
    timestamp: new Date().toISOString(),
  },
}];
"""


def task4_fix_kwargs(wf: dict) -> dict:
    """Fix kwargs JSON injection in Universal Proxy Build Request + Call Odoo API nodes."""
    log.info("  Processing: %s", wf.get("name"))
    nodes = wf.get("nodes", [])
    changed = False

    for node in nodes:
        name = node.get("name", "")
        typ  = node.get("type", "")

        # Fix Build Request code node
        if "build request" in name.lower() and typ == "n8n-nodes-base.code":
            code = node["parameters"].get("jsCode", "")
            if "odooPayload" not in code:
                # Remove any trailing return statement and append safe payload construction
                code_stripped = re.sub(r'\s*return\s+\[?\{.*', '', code, flags=re.DOTALL).rstrip()
                node["parameters"]["jsCode"] = code_stripped + SAFE_PAYLOAD_SUFFIX
                log.info("    ✓ '%s': appended safe odooPayload construction", name)
                changed = True

        # Fix Call Odoo API http node — use pre-serialized body
        if "call odoo api" in name.lower() and typ == "n8n-nodes-base.httpRequest":
            params = node.get("parameters", {})
            if params.get("specifyBody") != "string" or "odooPayload" not in params.get("body", ""):
                params["specifyBody"] = "string"
                params["body"]        = "={{ $json.odooPayload }}"
                # Remove any jsonBody / bodyParameters that used template interpolation
                params.pop("jsonBody",         None)
                params.pop("bodyParameters",   None)
                params.pop("bodyParametersUi", None)
                node["parameters"] = params
                log.info("    ✓ '%s': body switched to raw odooPayload reference", name)
                changed = True

    if not changed:
        log.info("    ! Nothing changed — nodes may already be fixed or named differently")

    return wf


# ---------------------------------------------------------------------------
# TASK 5 — Retry logic on all HTTP request nodes
# ---------------------------------------------------------------------------
def task5_add_retry(wf: dict) -> dict:
    """Add onError=retryOnFail / maxTries=3 / waitBetweenTries=2000 to every httpRequest node."""
    log.info("  Processing: %s", wf.get("name"))
    count = 0

    for node in wf.get("nodes", []):
        if node.get("type") != "n8n-nodes-base.httpRequest":
            continue
        if node.get("onError") == "retryOnFail" and node.get("maxTries", 0) >= 3:
            continue  # already set

        node["onError"]          = "retryOnFail"
        node["maxTries"]         = 3
        node["waitBetweenTries"] = 2000
        count += 1
        log.info("    ✓ Retry added to '%s'", node["name"])

    if count == 0:
        log.info("    ! All HTTP nodes already have retry, or none found")

    return wf


# ---------------------------------------------------------------------------
# TASK 6 — Replace NoOp in Error Monitor with Send Email node
# ---------------------------------------------------------------------------
ERROR_EMAIL_HTML = """\
<h2>Raport Erori Odoo Automat</h2>
<p><strong>Timp verificare:</strong> {{ $json.errors[0]?.lastSeen || 'N/A' }}</p>
<p><strong>Total erori unice:</strong> {{ $json.errors.length }}</p>
<hr>
{{ $json.content }}
"""


def task6_fix_error_monitor(wf: dict) -> dict:
    """Replace NoOp 'Log Errors' with emailSend node."""
    log.info("  Processing: %s", wf.get("name"))
    nodes = wf.get("nodes", [])

    for i, node in enumerate(nodes):
        is_noop = node.get("type") in ("n8n-nodes-base.noOp", "n8n-nodes-base.noop")
        name    = node.get("name", "")

        if is_noop and ("log" in name.lower() or "error" in name.lower() or "monitor" in name.lower()):
            email_node = {
                "id":          node.get("id", _new_node_id()),
                "name":        name,          # keep name so connections still work
                "type":        "n8n-nodes-base.emailSend",
                "typeVersion": 2,
                "position":    node.get("position", [0, 0]),
                "parameters": {
                    "fromEmail": "n8n-alerts@kookooandco.ro",
                    "toEmail":   "antonio@kookooandco.ro",
                    "subject":   "=[N8N Alert] {{ $json.title }} — {{ $json.errors.length }} erori Odoo",
                    "emailType": "html",
                    "html":      "=" + ERROR_EMAIL_HTML,
                },
                "credentials": {},   # Set SMTP credentials in N8N UI after deploy
            }
            nodes[i] = email_node
            log.info("    ✓ Replaced NoOp '%s' with emailSend node", name)
            log.info("      To: antonio@kookooandco.ro")
            log.info("      ACTION REQUIRED: Configure SMTP credentials in N8N UI!")
            break
    else:
        log.info("    ! No NoOp 'Log Errors' node found — check workflow manually")

    wf["nodes"] = nodes
    return wf


# ---------------------------------------------------------------------------
# TASK 7 — Fix double-escaping in Chatbot context nodes
# ---------------------------------------------------------------------------
def task7_fix_escaping(wf: dict) -> dict:
    """Remove esc() wrapper that causes double-escaping in Chatbot context nodes."""
    log.info("  Processing: %s", wf.get("name"))
    fixed = False

    target_nodes = ["Prepare Odoo Context", "No Odoo Context"]

    for node in wf.get("nodes", []):
        if node.get("type") != "n8n-nodes-base.code":
            continue
        if not any(t.lower() in node.get("name", "").lower() for t in target_nodes):
            continue

        code = node["parameters"].get("jsCode", "")

        if "const esc" not in code and "JSON.stringify(String(" not in code:
            log.info("    ! '%s' — esc() not found, skipping", node["name"])
            continue

        original_len = len(code)

        # Remove: const esc = (s) => JSON.stringify(String(s || '')).slice(1, -1);
        code = re.sub(
            r"const\s+esc\s*=\s*\(s\)\s*=>\s*JSON\.stringify\(String\(s\s*\|\|\s*''\)\)\.slice\(1,\s*-1\);?\s*\n?",
            "",
            code,
        )

        # Replace all esc(expression) calls with expression directly
        code = re.sub(r"\besc\(([^)]+)\)", r"\1", code)

        if len(code) != original_len:
            node["parameters"]["jsCode"] = code
            fixed = True
            log.info("    ✓ '%s' — esc() removed, raw values used", node["name"])

    if not fixed:
        log.info("    ! Nothing changed — verify manually")

    return wf


# ---------------------------------------------------------------------------
# TASK 8 — Audit log node in Universal Proxy
# ---------------------------------------------------------------------------
AUDIT_LOG_CODE = """\
// AUDIT LOG — loghează fiecare acces la Universal Proxy (metadata only)
const req  = $('Build Request').first().json;
const resp = $input.first().json;

console.log(JSON.stringify({
  timestamp:       new Date().toISOString(),
  model:           req.model   || 'unknown',
  method:          req.method  || 'unknown',
  success:         resp.success ?? (resp.error == null),
  recordsReturned: resp.count  || (Array.isArray(resp.result) ? resp.result.length : 0),
  // Date efective NU se loghează — doar metadata
}));

// Pass-through — nu modifică datele
return $input.all();
"""


def task8_add_audit_log(wf: dict) -> dict:
    """Insert Audit Log code node between Format Response and Respond nodes."""
    log.info("  Processing: %s", wf.get("name"))

    nodes       = wf.get("nodes", [])
    connections = wf.get("connections", {})

    format_node  = next((n for n in nodes if "format response" in n.get("name", "").lower()), None)
    respond_node = next(
        (n for n in nodes if n.get("type") in
         ("n8n-nodes-base.respondToWebhook", "n8n-nodes-base.respond")
         or "respond" in n.get("name", "").lower()),
        None,
    )

    if not format_node:
        log.info("    ! 'Format Response' node not found — skipping")
        return wf
    if not respond_node:
        log.info("    ! 'Respond' node not found — skipping")
        return wf

    # Avoid double-insertion
    targets = _connections_from(connections, format_node["name"])
    if any("Audit Log" in t.get("node", "") for t in targets):
        log.info("    ! Audit Log already present — skipping")
        return wf

    pos_x = format_node.get("position", [0, 0])[0]
    pos_y = format_node.get("position", [0, 0])[1]

    audit_node = {
        "id":          _new_node_id(),
        "name":        "Audit Log",
        "type":        "n8n-nodes-base.code",
        "typeVersion": 2,
        "position":    [pos_x + 220, pos_y],
        "parameters":  {"jsCode": AUDIT_LOG_CODE, "mode": "runOnceForAllItems"},
    }

    wf = _insert_node_after(wf, format_node["name"], audit_node)
    log.info(
        "    ✓ Audit Log inserted: '%s' → Audit Log → '%s'",
        format_node["name"],
        respond_node["name"],
    )
    return wf


# ---------------------------------------------------------------------------
# Save modified workflows
# ---------------------------------------------------------------------------
def save_modified(wf_id: str, wf: dict):
    MODIFIED_DIR.mkdir(parents=True, exist_ok=True)
    path = MODIFIED_DIR / f"workflow_modified_{wf_id}.json"
    path.write_text(json.dumps(wf, indent=2, ensure_ascii=False))
    log.info("    Saved → %s", path)


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="N8N Security Audit & Remediation")
    parser.add_argument("--task",    type=str, default="all",
                        help="Run specific task (0-8 or 'all')")
    parser.add_argument("--dry-run", action="store_true",
                        help="Fetch + transform but DO NOT push to N8N")
    args = parser.parse_args()

    if not N8N_API_KEY:
        log.error("N8N_API_KEY environment variable is not set!")
        log.error("  export N8N_API_KEY=your_key_here")
        sys.exit(1)

    log.info("=" * 60)
    log.info("N8N Security Audit & Remediation — Kookoo & Co")
    log.info("Instance : %s", N8N_BASE_URL)
    log.info("Dry-run  : %s", args.dry_run)
    log.info("Task     : %s", args.task)
    log.info("Date     : %s", datetime.now().isoformat())
    log.info("=" * 60)

    run_all  = args.task == "all"
    run_task = lambda t: run_all or args.task == str(t)

    # ── PASUL 0 ──────────────────────────────────────────────────────────────
    if run_task(0):
        workflows = step0_backup()
        if not workflows:
            log.error("No workflows fetched — aborting")
            sys.exit(1)
    else:
        log.info("Loading workflows from local backups …")
        workflows = load_backups()
        if not workflows:
            log.error("No local backups found.  Run with --task 0 first.")
            sys.exit(1)

    # ── TASK 1: Auth Check ───────────────────────────────────────────────────
    if run_task(1):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 1: WEBHOOK AUTHENTICATION")
        log.info("=" * 60)
        for wf_id in WEBHOOK_WORKFLOW_IDS:
            if wf_id in workflows:
                workflows[wf_id] = task1_add_auth_check(wf_id, workflows[wf_id])
        if not args.dry_run:
            webhook_secret = task1_create_webhook_secret()
        else:
            log.info("  [dry-run] Skipping WEBHOOK_SECRET creation")
            webhook_secret = "kk_<would_be_generated_on_real_run>"

    # ── TASK 2: CORS ─────────────────────────────────────────────────────────
    if run_task(2):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 2: FIX CORS WILDCARD (Chatbot)")
        log.info("=" * 60)
        wf_id = "KxauCQPXgHNG8osw"
        if wf_id in workflows:
            workflows[wf_id] = task2_fix_cors(workflows[wf_id])

    # ── TASK 3: Multi-model query ─────────────────────────────────────────────
    if run_task(3):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 3: FIX MULTI-MODEL QUERY (Chatbot)")
        log.info("=" * 60)
        wf_id = "KxauCQPXgHNG8osw"
        if wf_id in workflows:
            workflows[wf_id] = task3_fix_multi_model(workflows[wf_id])

    # ── TASK 4: kwargs injection ──────────────────────────────────────────────
    if run_task(4):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 4: FIX KWARGS JSON INJECTION (Universal Proxy)")
        log.info("=" * 60)
        wf_id = "4CihdWw0rltCGmeLKE7RD"
        if wf_id in workflows:
            workflows[wf_id] = task4_fix_kwargs(workflows[wf_id])

    # ── TASK 5: Retry logic ───────────────────────────────────────────────────
    if run_task(5):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 5: ADD RETRY LOGIC (all workflows)")
        log.info("=" * 60)
        for wf_id in WORKFLOWS:
            if wf_id in workflows:
                workflows[wf_id] = task5_add_retry(workflows[wf_id])

    # ── TASK 6: Error Monitor email ───────────────────────────────────────────
    if run_task(6):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 6: FIX ERROR MONITOR (email notification)")
        log.info("=" * 60)
        wf_id = "KMwFuBf5gtzXnXl0"
        if wf_id in workflows:
            workflows[wf_id] = task6_fix_error_monitor(workflows[wf_id])

    # ── TASK 7: Double-escaping ───────────────────────────────────────────────
    if run_task(7):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 7: FIX DOUBLE-ESCAPING (Chatbot)")
        log.info("=" * 60)
        wf_id = "KxauCQPXgHNG8osw"
        if wf_id in workflows:
            workflows[wf_id] = task7_fix_escaping(workflows[wf_id])

    # ── TASK 8: Audit log ─────────────────────────────────────────────────────
    if run_task(8):
        log.info("")
        log.info("=" * 60)
        log.info("TASK 8: ADD AUDIT LOG (Universal Proxy)")
        log.info("=" * 60)
        wf_id = "4CihdWw0rltCGmeLKE7RD"
        if wf_id in workflows:
            workflows[wf_id] = task8_add_audit_log(workflows[wf_id])

    # ── Save modified JSONs locally ───────────────────────────────────────────
    log.info("")
    log.info("=" * 60)
    log.info("SAVING MODIFIED WORKFLOWS LOCALLY")
    log.info("=" * 60)
    for wf_id, wf in workflows.items():
        save_modified(wf_id, wf)

    # ── Push to N8N (unless dry-run) ──────────────────────────────────────────
    if args.dry_run:
        log.info("")
        log.info("DRY-RUN: Changes NOT pushed to N8N")
        log.info("Review workflow_modified/ and re-run without --dry-run to deploy.")
        return

    log.info("")
    log.info("=" * 60)
    log.info("PUSHING CHANGES TO N8N")
    log.info("=" * 60)

    ok_count = 0
    for wf_id, wf in workflows.items():
        wf_name = WORKFLOWS.get(wf_id, wf_id)
        log.info("  Updating: %s (%s)", wf_name, wf_id)
        try:
            result = push_workflow(wf_id, wf)
            active = result.get("active", "?")
            log.info("    ✓ OK (active=%s)", active)
            ok_count += 1
        except Exception as exc:
            log.error("    ✗ FAILED: %s", exc)

    log.info("")
    log.info("=" * 60)
    log.info("SUMMARY: %d/%d workflows updated successfully", ok_count, len(workflows))
    log.info("=" * 60)

    if run_task(1) and not args.dry_run:
        log.info("")
        log.info("WEBHOOK_SECRET to configure in client apps: %s", webhook_secret)


if __name__ == "__main__":
    main()
