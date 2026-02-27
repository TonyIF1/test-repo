# WhatsApp ↔ Odoo AI Agent — Documentație Completă

## Arhitectura workflow-ului

```
WhatsApp Trigger
       ↓
Filter Text Messages
  └─ NON-TEXT → Send "Nu pot procesa acest tip de mesaj" → STOP
       ↓
Odoo AI Agent (LangChain)
  ├── LLM: Claude Sonnet (anthropicApi)
  ├── Memory: Postgres (session_id = număr telefon)
  ├── Tool: odoo_universal_proxy    → orice model Odoo, orice filtru
  ├── Tool: odoo_sales_analytics    → rapoarte, top produse/clienți, marjă
  ├── Tool: odoo_data_endpoints     → query-uri rapide predefinite
  └── Tool: odoo_kb_search          → proceduri documentate
       ↓
cleanAnswer (strip markdown → plain text WhatsApp-safe)
       ↓
24h Window Check (timestamp ultimului mesaj primit)
       ↓
Within 24h?
  ├─ DA  → Send Answer (whatsAppApi)
  └─ NU  → Reopen Conversation (template Meta aprobat)
               ↓
           Send Answer (whatsAppApi)
```

---

## Webhook URL-uri confirmate

| Tool n8n | Webhook URL | Autentificare |
|----------|-------------|--------------|
| `odoo_universal_proxy` | `/webhook/odoo-universal-proxy` | Header `x-api-key` |
| `odoo_sales_analytics` | `/webhook/odoo-sales-tools` | fără |
| `odoo_data_endpoints` | `/webhook/odoo-data-endpoints` | fără |
| `odoo_kb_search` | `/webhook/odoo-kb-search` | fără |

> **IMPORTANT:** URL-ul pentru `odoo_data_endpoints` trebuie verificat în n8n
> înainte de import. Dacă lipsește workflow-ul în n8n, tool-ul va eșua silențios.

---

## Credențiale necesare

| Nod | Credențial n8n | De unde |
|-----|---------------|---------|
| WhatsApp Trigger | `whatsAppTriggerApi` | Meta Developer Console → App → WhatsApp → API Setup |
| Claude Sonnet | `anthropicApi` | console.anthropic.com → API Keys |
| Conversation Memory | `postgres` | Supabase sau orice Postgres |
| Send Answer | `whatsAppApi` | Meta Developer Console → token permanent + Phone Number ID |
| Reopen Conversation | același `whatsAppApi` | — |

---

## Pași de setup — în ordine

### Pasul 1 — Pregătire bază de date

Rulează o singură dată în Supabase / Postgres:

```sql
CREATE TABLE kookoo_wa_memory (
  id         SERIAL PRIMARY KEY,
  session_id TEXT NOT NULL,
  message    JSONB NOT NULL,
  created_at TIMESTAMP DEFAULT NOW()
);

-- OBLIGATORIU: index pentru performanță
CREATE INDEX idx_kookoo_wa_memory_session
  ON kookoo_wa_memory(session_id);
```

### Pasul 2 — Creare template Meta (face înainte de import)

1. Intri în [Meta Business Manager](https://business.facebook.com) → WhatsApp Manager → Message Templates
2. Creezi un template de tip **UTILITY**, ex:
   - **Nume:** `reactivare_conversatie`
   - **Limbă:** `ro` (română) sau `en_US`
   - **Body:** `Bună ziua! Am un răspuns pentru dvs. Continuăm conversația.`
3. Aștepți aprobarea (ore–zile)
4. Notezi `template_name` și `language_code` — le pui în nodul **Reopen Conversation**

### Pasul 3 — Import workflow în n8n

`Workflows → Import from file → selectezi JSON-ul`

### Pasul 4 — Configurare credențiale

Deschizi fiecare nod marcat cu **REPLACE** și asociezi credențialele din pasul 0.

### Pasul 5 — Înlocuire Phone Number ID

În nodurile **Send Answer** și **Reopen Conversation** înlocuiești `REPLACE_PHONE_NUMBER_ID` cu ID-ul real din:

`Meta Developer Console → WhatsApp → API Setup → Phone Number ID`

### Pasul 6 — Configurare template în nodul Reopen Conversation

```json
{
  "template": {
    "name": "reactivare_conversatie",
    "language": { "code": "ro" }
  }
}
```

### Pasul 7 — Activare workflow + obținere webhook URL

1. Activezi workflow-ul (toggle ON)
2. Deschizi nodul **WhatsApp Trigger**
3. Copiezi **Webhook URL** generat de n8n
4. Copiezi **Verify Token** generat de n8n

### Pasul 8 — Înregistrare webhook la Meta

`Meta Developer Console → WhatsApp → Configuration → Webhook`

- **Callback URL:** URL-ul de la pasul 7
- **Verify Token:** token-ul de la pasul 7
- **Subscribed fields:** `messages`

Dai **Verify and Save**. Meta face un GET pe URL-ul tău pentru confirmare — workflow-ul trebuie să fie activ.

### Pasul 9 — Test

Adaugi numărul tău de test în:
`Meta Developer Console → WhatsApp → API Setup → To`

Trimiți un mesaj și verifici execuțiile în n8n.

---

## Securitate

- **Nu hardcoda API key-uri** în descrieri sau documentație publică.
- Cheia Universal Proxy se stochează **exclusiv** în credential-ul n8n sau ca variabilă de mediu n8n (`N8N_ODOO_PROXY_KEY`).
- Dacă o cheie a fost expusă public → **rotire imediată** înainte de orice altceva.

### Cum stochezi cheia corect în n8n

`Settings → Variables → New Variable`
- Name: `ODOO_PROXY_KEY`
- Value: `<cheia_ta>`

În nodul `odoo_universal_proxy` folosești: `{{ $vars.ODOO_PROXY_KEY }}`

---

## Note despre nodul cleanAnswer

Nodul `cleanAnswer` face:
1. Strip markdown (`**bold**`, `_italic_`, `` `code` ``, `###`) → plain text
2. Normalizare newline-uri excesive → maxim 2 consecutive
3. Trunchiere la 4096 caractere (limita WhatsApp)

Dacă răspunsul agentului conține tabele sau liste complexe, vor fi convertite în text liniar.

---

## Gestionare erori recomandate

| Scenariu | Comportament recomandat |
|----------|------------------------|
| Tool Odoo returnează eroare | Agentul răspunde "Nu am putut accesa datele, încearcă din nou" |
| Mesaj non-text (audio, imagine) | Răspuns automat: "Momentan procesez doar mesaje text" |
| Timeout agent > 30s | Răspuns fallback + log în n8n |
| Template Meta neaprobat | Nodul eșuează — verifici Status în Meta Business Manager |

---

## Mentenanță memorie conversație

Memoria crește nelimitat. Planifică o curățare periodică:

```sql
-- Șterge sesiuni mai vechi de 30 de zile
DELETE FROM kookoo_wa_memory
WHERE created_at < NOW() - INTERVAL '30 days';
```

Poți pune asta ca un workflow n8n separat cu Schedule Trigger (zilnic).
