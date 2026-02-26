#!/bin/bash
# Script import automata workflow-uri n8n
# Rulati acest script de pe o masina cu acces la internet

N8N_URL="https://kookooandco.app.n8n.cloud"
API_KEY="n8n_api_eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJkNjg4Y2FkOS0zMWEyLTQ4NmQtODc0OC1hZWU0MzE2N2YyMjciLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiNjdlZWFhNTQtM2E0Zi00YTQ2LTgwNjUtMTBmNzhlZDgxYWIzIiwiaWF0IjoxNzcyMTE5NDMyfQ.OzN2W5P3xK2XX1l26wIh6U1Z_2FA7S_oJqQJ1DspD1g"
TEMPLATES_DIR="./workflows/templates"

echo "=== n8n Workflow Import Script ==="
echo "URL: $N8N_URL"
echo ""

# Test conexiune
echo "[1/5] Testare conexiune..."
STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
  -H "X-N8N-API-KEY: $API_KEY" \
  "$N8N_URL/api/v1/workflows")

if [ "$STATUS" != "200" ]; then
  echo "EROARE: Conexiune esuata (HTTP $STATUS). Verificati URL-ul si API key-ul."
  exit 1
fi
echo "OK - Conexiune reusita"
echo ""

# Lista workflow-uri existente
echo "[2/5] Workflow-uri existente:"
curl -s \
  -H "X-N8N-API-KEY: $API_KEY" \
  "$N8N_URL/api/v1/workflows" | python3 -c "
import json, sys
data = json.load(sys.stdin)
workflows = data.get('data', [])
if not workflows:
    print('  (niciun workflow gasit)')
for wf in workflows:
    status = 'ACTIV' if wf.get('active') else 'inactiv'
    print(f'  - [{status}] {wf[\"name\"]} (id: {wf[\"id\"]})')
"
echo ""

# Import template-uri
echo "[3/5] Import template-uri..."
IMPORTED=0
FAILED=0

for template in "$TEMPLATES_DIR"/*.json; do
  name=$(basename "$template" .json)
  echo -n "  Importand $name... "

  response=$(curl -s -w "\n%{http_code}" \
    -X POST \
    -H "X-N8N-API-KEY: $API_KEY" \
    -H "Content-Type: application/json" \
    -d @"$template" \
    "$N8N_URL/api/v1/workflows")

  http_code=$(echo "$response" | tail -1)
  body=$(echo "$response" | head -1)

  if [ "$http_code" = "200" ] || [ "$http_code" = "201" ]; then
    wf_id=$(echo "$body" | python3 -c "import json,sys; print(json.load(sys.stdin).get('id','?'))" 2>/dev/null)
    echo "OK (id: $wf_id)"
    IMPORTED=$((IMPORTED + 1))
  else
    echo "EROARE (HTTP $http_code)"
    echo "    Detalii: $(echo "$body" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('message', str(d)))" 2>/dev/null)"
    FAILED=$((FAILED + 1))
  fi
done

echo ""
echo "[4/5] Rezultat: $IMPORTED importate cu succes, $FAILED esecuri"
echo ""

# Lista finala
echo "[5/5] Toate workflow-urile dupa import:"
curl -s \
  -H "X-N8N-API-KEY: $API_KEY" \
  "$N8N_URL/api/v1/workflows" | python3 -c "
import json, sys
data = json.load(sys.stdin)
for wf in data.get('data', []):
    status = '✓ ACTIV' if wf.get('active') else '○ inactiv'
    print(f'  [{status}] {wf[\"name\"]}')
"

echo ""
echo "=== Import complet ==="
echo "Deschide n8n si configureaza credentialele in fiecare workflow importat."
