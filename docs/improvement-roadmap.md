# Plan de Imbunatatire n8n - Roadmap Pas cu Pas

**Versiune:** 1.0
**Data:** 2026-02-26

---

## Faza 1: Securitate de Baza (Saptamana 1-2)
**Prioritate: CRITICA | Efort: Scazut**

### Pas 1.1 — Migreaza toate credentialele in Credentials Store

**Timp estimat:** 2-4 ore

**Actiuni:**
1. Deschide n8n → Settings → Credentials
2. Pentru fiecare tip de credentiala (API Keys, DB passwords, tokens):
   - Click "New Credential"
   - Selecteaza tipul corect
   - Completeaza valorile
   - Salveaza cu un nume descriptiv (ex: `Stripe API - Production`)
3. In fiecare workflow, inlocuieste valorile hardcodate cu referinte la credentiale
4. Verifica ca niciun nod nu mai contine valori in plaintext

**Verificare:**
```bash
# Exporta toate workflow-urile si cauta credentiale hardcodate
grep -r "password\|apiKey\|secret\|token" workflows/ | grep -v "credential"
```

---

### Pas 1.2 — Activeaza autentificarea pe toate Webhook-urile

**Timp estimat:** 1-2 ore

**Actiuni:**
1. Lista toate workflow-urile cu Webhook trigger
2. Pentru fiecare webhook:
   - Deschide nodul Webhook
   - Authentication → Header Auth
   - Creaza credential nou: Header Name = `X-Webhook-Secret`, Value = string random de 32+ caractere
3. Actualizeaza toate sistemele care apeleaza webhook-urile cu noul header
4. Testeaza fiecare webhook cu si fara header

**Generator secret (rulati in terminal):**
```bash
openssl rand -hex 32
```

---

### Pas 1.3 — Configureaza Error Workflow Global

**Timp estimat:** 1 ora

**Actiuni:**
1. Importa template-ul din `workflows/templates/error-handler-global.json`
2. Configureaza credentialele Slack in nod
3. Seteaza `SLACK_ERROR_CHANNEL` in n8n Environment Variables
4. Opteaza sau creaza tabelul `n8n_error_log` in baza de date:
```sql
CREATE TABLE n8n_error_log (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    workflow_id VARCHAR(100),
    workflow_name VARCHAR(255),
    execution_id VARCHAR(100),
    error_message TEXT,
    node_name VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_error_log_timestamp ON n8n_error_log(timestamp);
```
5. Activeaza workflow-ul Error Handler
6. In fiecare workflow critic: Settings → Error Workflow → selecteaza Error Handler

---

## Faza 2: Rezilienta si Performance (Saptamana 3-4)
**Prioritate: INALTA | Efort: Mediu**

### Pas 2.1 — Adauga Timeout pe toate HTTP Request-urile

**Timp estimat:** 1-2 ore

**Actiuni:**
1. In n8n, cauta toate nodurile de tip `HTTP Request`
2. Pentru fiecare nod:
   - Options → Timeout: `30000` (30 secunde)
   - Activeaza "Retry On Fail": Yes
   - Max Tries: `3`
   - Wait Between Tries: `2000` ms
   - "Continue On Fail": Yes (pentru a gestiona erorile)
3. Adauga dupa fiecare HTTP Request un nod `IF` care verifica `$json.error`

**Reguli timeout pe tip de operatie:**
| Tip Operatie | Timeout Recomandat |
|-------------|-------------------|
| REST API simplu | 10,000 ms |
| Upload fisier mic (<1MB) | 30,000 ms |
| Operatie DB | 15,000 ms |
| Generare raport | 120,000 ms |
| Webhook response | 5,000 ms |

---

### Pas 2.2 — Implementeaza Batching pentru Volume Mari

**Timp estimat:** 2-4 ore per workflow

**Actiuni pentru fiecare workflow care proceseaza >100 itemi:**
1. Identifica punctul unde se incarca volumul de date
2. Adauga `SplitInBatches` dupa incarcare cu `Batch Size = 50-200`
3. Adauga `Wait` node dupa procesarea unui batch: 500ms-2000ms (in functie de API)
4. Muta logica de procesare in interiorul loop-ului
5. Adauga un nod de aggregare rezultate la final (dupa ce loop-ul se termina)

**Schema arhitectura batch:**
```
[Trigger] → [Incarca Date cu LIMIT] → [SplitInBatches]
                                              ↓
                                    [Proceseaza Batch]
                                              ↓
                                      [Wait 1s]
                                              ↓
                              [SplitInBatches - continue]
                                              ↓
                                    [Agregare rezultate]
```

---

### Pas 2.3 — Implementeaza Idempotency

**Timp estimat:** 2-3 ore per workflow

**Actiuni:**
1. Identifica operatiile care nu trebuie duplicate (INSERT, email send, plati)
2. Pentru fiecare operatie:
   - Adauga un check inainte: `SELECT COUNT(*) FROM ... WHERE unique_key = ...`
   - Daca exista deja → skip
   - Daca nu → proceseaza si marcheaza

**Pattern SQL upsert:**
```sql
INSERT INTO table (unique_key, data, created_at)
VALUES ($1, $2, NOW())
ON CONFLICT (unique_key) DO UPDATE SET
  updated_at = NOW(),
  retry_count = table.retry_count + 1
RETURNING id, (xmax = 0) as inserted;
```

---

## Faza 3: Observabilitate (Saptamana 5-6)
**Prioritate: MEDIE | Efort: Mediu**

### Pas 3.1 — Centralizare Log-uri

**Timp estimat:** 4-8 ore

**Optiuni (alege una):**

**A. Grafana Loki (recomandat pentru self-hosted):**
```bash
# docker-compose.yml adaugare
loki:
  image: grafana/loki:latest
  ports: ["3100:3100"]

grafana:
  image: grafana/grafana:latest
  ports: ["3000:3000"]
```
Configureaza n8n sa trimita log-uri catre Loki prin HTTP.

**B. ELK Stack:**
- Elasticsearch + Logstash + Kibana
- Mai complex dar mai puternic pentru analiza

**C. CloudWatch / Datadog (pentru cloud):**
- Solutie managed, zero maintenance

**Structura log recomandata (JSON):**
```json
{
  "level": "info|warn|error",
  "timestamp": "ISO8601",
  "workflowId": "string",
  "workflowName": "string",
  "executionId": "string",
  "nodeId": "string",
  "nodeName": "string",
  "message": "string",
  "metadata": {}
}
```

---

### Pas 3.2 — Dashboard Monitorizare

**Timp estimat:** 3-4 ore

**Metrici de urmarit:**
1. **Rata de succes:** % executii reusiate / total executii
2. **Durata medie executie:** per workflow, trend in timp
3. **Volume procesate:** nr itemi / zi / workflow
4. **Erori frecvente:** top 10 erori pe tip si workflow
5. **Queue depth:** executii in asteptare

**Query Grafana exemplu (pentru PostgreSQL):**
```sql
SELECT
  DATE_TRUNC('hour', timestamp) as time,
  workflow_name,
  COUNT(*) FILTER (WHERE status = 'success') as successes,
  COUNT(*) FILTER (WHERE status = 'error') as errors,
  AVG(duration_ms) as avg_duration_ms
FROM n8n_execution_log
WHERE timestamp > NOW() - INTERVAL '7 days'
GROUP BY 1, 2
ORDER BY 1;
```

---

### Pas 3.3 — Alerte Automate

**Timp estimat:** 2-3 ore

**Alerte recomandate:**
| Conditie | Severitate | Canal |
|---------|-----------|-------|
| Workflow esuat 3x consecutiv | CRITICA | PagerDuty + Slack |
| Durata executie > 2x media | AVERTIZARE | Slack |
| Nicio executie in >2h (pentru triggere frecvente) | CRITICA | Slack |
| Rata erori > 10% in ultima ora | AVERTIZARE | Slack |
| Queue > 100 executii in asteptare | AVERTIZARE | Slack |

---

## Faza 4: Mentenabilitate pe Termen Lung (Saptamana 7-8)
**Prioritate: MEDIE | Efort: Inalt**

### Pas 4.1 — Standardizare Naming si Organizare

**Conventie de denumire workflow-uri:**
```
[DOMENIU] Actiune - Trigger
Exemple:
- [CRM] Sync Contacte - Webhook
- [BILLING] Procesare Facturi - Daily 02:00
- [EMAIL] Newsletter Saptamanal - Manual
- [INFRA] Backup DB - Nightly
```

**Conventie noduri:**
```
Verb + Obiect + Context
Exemple:
- "Fetch Useri Activi din CRM"
- "Valideaza Schema Request"
- "Trimite Email Confirmare"
- "Salveaza Rezultat in DB"
```

**Structura foldere n8n:**
```
Workflows/
├── CRM/
├── Billing/
├── Email/
├── Infra/
├── Templates/
└── _Archive/
```

---

### Pas 4.2 — Versionare si Backup Workflow-uri

**Timp estimat:** 2-4 ore setup + automatizare

**Strategie Git pentru workflow-uri:**
```bash
# Script export automat (n8n API)
#!/bin/bash
N8N_URL="http://localhost:5678"
API_KEY="your-n8n-api-key"
OUTPUT_DIR="./workflows/backup/$(date +%Y-%m-%d)"

mkdir -p "$OUTPUT_DIR"

# Lista toate workflow-urile
WORKFLOWS=$(curl -s -H "X-N8N-API-KEY: $API_KEY" \
  "$N8N_URL/api/v1/workflows" | jq -r '.data[].id')

# Exporta fiecare workflow
for id in $WORKFLOWS; do
  curl -s -H "X-N8N-API-KEY: $API_KEY" \
    "$N8N_URL/api/v1/workflows/$id" \
    > "$OUTPUT_DIR/workflow-$id.json"
done

# Commit automat
git add "$OUTPUT_DIR"
git commit -m "chore: backup n8n workflows $(date +%Y-%m-%d)"
git push
```

**Schedule:** Rulati script-ul zilnic via cron:
```cron
0 3 * * * /path/to/backup-n8n-workflows.sh
```

---

### Pas 4.3 — Code Review Process pentru Workflow-uri

**Checklist review inainte de deploy:**

```markdown
## N8N Workflow Review Checklist

### Securitate
- [ ] Niciun credential hardcodat
- [ ] Webhook-uri autentificate
- [ ] Input extern validat
- [ ] Date sensibile maschate in log-uri

### Functionalitate
- [ ] Testat cu date reale (nu doar test data)
- [ ] Edge cases acoperite (input gol, erori API)
- [ ] Error handling configurat
- [ ] Idempotency verificata

### Performanta
- [ ] Timeout pe toate HTTP requests
- [ ] Batch size rezonabil pentru volume mari
- [ ] Rate limiting respectat

### Mentenabilitate
- [ ] Nume descriptive pentru noduri si workflow
- [ ] Descriere workflow completata
- [ ] Tags aplicate
- [ ] Error Workflow setat

Reviewer: _________________
Data: _________________
```

---

## Timeline Rezumat

```
Saptamana 1-2: SECURITATE (Impact IMEDIAT)
  ✓ Credentials Store
  ✓ Webhook auth
  ✓ Error Handler global

Saptamana 3-4: REZILIENTA (Stabilitate)
  ✓ HTTP Timeouts + Retry
  ✓ Batching
  ✓ Idempotency

Saptamana 5-6: OBSERVABILITATE (Vizibilitate)
  ✓ Log centralizat
  ✓ Dashboard
  ✓ Alerte

Saptamana 7-8: MENTENABILITATE (Longevitate)
  ✓ Naming conventions
  ✓ Backup automatizat
  ✓ Review process
```

---

## Resurse Utile

- [n8n Documentation](https://docs.n8n.io)
- [n8n Community Forum](https://community.n8n.io)
- [n8n API Reference](https://docs.n8n.io/api/)
- [n8n Security Best Practices](https://docs.n8n.io/hosting/security/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
