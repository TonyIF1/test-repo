# Prompt pentru Claude Cowork — Implementare Workflow WhatsApp ↔ Odoo

## Context

Trebuie să construiești un workflow n8n complet și corect pentru un agent AI
care răspunde la mesaje WhatsApp folosind date din Odoo.

Documentația completă cu arhitectura, URL-urile și pașii de setup se află în
`WORKFLOW_DOCUMENTATION.md` din același repo.

---

## Task-ul tău

Generează fișierul `whatsapp_odoo_agent.workflow.json` — un workflow n8n valid,
importabil direct, care implementează exact arhitectura de mai jos.

---

## Arhitectura obligatorie (în ordinea nodurilor)

```
1. WhatsApp Trigger
2. Filter Text Messages
   └─ branch NON-TEXT → Send Unsupported Message → STOP
3. Odoo AI Agent (LangChain Agent node)
   ├── LLM: Claude Sonnet 3.5 (model: claude-sonnet-4-5)
   ├── Memory: Postgres Chat Memory (session_id din numărul de telefon WhatsApp)
   └── Tools (4 HTTP Request nodes):
       a. odoo_universal_proxy   → POST /webhook/odoo-universal-proxy
       b. odoo_sales_analytics   → POST /webhook/odoo-sales-tools
       c. odoo_data_endpoints    → POST /webhook/odoo-data-endpoints
       d. odoo_kb_search         → POST /webhook/odoo-kb-search
4. cleanAnswer (Code node — strip markdown, max 4096 chars)
5. 24h Window Check (Code node — compară timestamp mesaj primit cu NOW())
6. IF node: within24h
   ├─ TRUE  → Send Answer (WhatsApp node)
   └─ FALSE → Reopen Conversation (WhatsApp node, template)
                  ↓
              Send Answer (WhatsApp node)
```

---

## Reguli de implementare

### Credențiale (placeholder-uri — userul le completează după import)

Folosește aceste nume exacte de credențiale n8n:

| Nod | Credential type | Credential name |
|-----|----------------|-----------------|
| WhatsApp Trigger | `whatsAppTriggerApi` | `WhatsApp Trigger API` |
| Claude Sonnet | `anthropicApi` | `Anthropic API` |
| Postgres Memory | `postgres` | `Postgres DB` |
| Send Answer | `whatsAppApi` | `WhatsApp API` |
| Reopen Conversation | `whatsAppApi` | `WhatsApp API` |

### Phone Number ID

În nodurile Send Answer și Reopen Conversation, folosește placeholder:
`REPLACE_PHONE_NUMBER_ID`

### API Key Universal Proxy

**NU hardcoda** cheia în JSON. Folosește expresia n8n:
`{{ $vars.ODOO_PROXY_KEY }}`

Header-ul HTTP pentru `odoo_universal_proxy`:
```
x-api-key: {{ $vars.ODOO_PROXY_KEY }}
```

### Extragere date din mesajul WhatsApp

Din payload-ul WhatsApp Trigger extrage:
```javascript
// Număr telefon (session_id pentru memorie)
const phone = $json.entry[0].changes[0].value.messages[0].from;

// Textul mesajului
const text = $json.entry[0].changes[0].value.messages[0].text.body;

// Timestamp mesaj (Unix seconds)
const ts = $json.entry[0].changes[0].value.messages[0].timestamp;
```

### Filtrul non-text

Condiție: `$json.entry[0].changes[0].value.messages[0].type !== "text"`

Mesaj de răspuns pentru non-text:
`"Momentan procesez doar mesaje text. Te rog să îmi scrii întrebarea."`

### Nodul cleanAnswer (Code node)

```javascript
const raw = $input.first().json.output || "";

// Strip markdown
let clean = raw
  .replace(/\*\*(.*?)\*\*/g, '$1')
  .replace(/\*(.*?)\*/g, '$1')
  .replace(/`{1,3}[^`]*`{1,3}/g, '')
  .replace(/#{1,6}\s/g, '')
  .replace(/\n{3,}/g, '\n\n')
  .trim();

// WhatsApp limit
if (clean.length > 4096) {
  clean = clean.substring(0, 4090) + '...';
}

return [{ json: { answer: clean } }];
```

### Nodul 24h Window Check (Code node)

```javascript
const msgTimestamp = parseInt(
  $('WhatsApp Trigger').first().json
    .entry[0].changes[0].value.messages[0].timestamp
) * 1000;

const now = Date.now();
const diffMs = now - msgTimestamp;
const within24h = diffMs < 24 * 60 * 60 * 1000;

return [{ json: { within24h, diffMs } }];
```

### Nodul IF within24h

Condiție: `{{ $json.within24h }}` equals `true`

### Nodul Reopen Conversation (template)

```json
{
  "messaging_product": "whatsapp",
  "to": "{{ $('WhatsApp Trigger').first().json.entry[0].changes[0].value.messages[0].from }}",
  "type": "template",
  "template": {
    "name": "REPLACE_TEMPLATE_NAME",
    "language": { "code": "ro" }
  }
}
```

### Tool descriptions pentru LangChain Agent

Fiecare tool HTTP trebuie să aibă o descriere clară ca să știe agentul când să îl folosească:

- **odoo_universal_proxy**: `Folosit pentru a interoga orice model Odoo (sale.order, product.product, res.partner etc.) cu filtre personalizate. Input: { model, domain, fields, limit }`
- **odoo_sales_analytics**: `Rapoarte de vânzări: top produse, top clienți, marjă. Input: { report_type, date_from, date_to }`
- **odoo_data_endpoints**: `Query-uri rapide predefinite pentru date frecvente (stoc, comenzi recente, clienți activi). Input: { endpoint_name, params }`
- **odoo_kb_search**: `Caută în baza de cunoștințe proceduri și instrucțiuni documentate. Input: { query }`

---

## Validări înainte de a returna JSON-ul

Bifează că workflow-ul generat:

- [ ] Are exact 4 tool-uri în agentul LangChain
- [ ] `odoo_data_endpoints` are URL `/webhook/odoo-data-endpoints` (nu lipsește)
- [ ] Nu conține nicio cheie API hardcodată — folosește `$vars.ODOO_PROXY_KEY`
- [ ] Fluxul FALSE din IF continuă cu Send Answer după Reopen Conversation
- [ ] Filtrul non-text are ramură de fallback cu mesaj către utilizator
- [ ] Nodul cleanAnswer este între Agent și 24h Check
- [ ] Tabela Postgres pentru memorie folosește `session_id` = numărul de telefon
- [ ] Credențialele folosesc exact numele din tabelul de mai sus

---

## Output așteptat

Un singur fișier: `whatsapp_odoo_agent.workflow.json`

JSON valid n8n, importabil direct via `Workflows → Import from file`.

Include și la final un bloc `## Setup checklist` în comentariile workflow-ului
(câmpul `meta.description`) cu toți pașii din `WORKFLOW_DOCUMENTATION.md`.
