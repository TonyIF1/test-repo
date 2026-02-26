# Audit Complet Workflow-uri n8n

**Data auditului:** 2026-02-26
**Versiune n8n recomandata:** >= 1.30.x
**Status:** Framework de audit + best practices

---

## Cuprins

1. [Rezumat Executiv](#1-rezumat-executiv)
2. [Categorii de Audit](#2-categorii-de-audit)
3. [Checklist Securitate](#3-checklist-securitate)
4. [Checklist Performanta](#4-checklist-performanta)
5. [Checklist Fiabilitate & Error Handling](#5-checklist-fiabilitate--error-handling)
6. [Checklist Mentenabilitate](#6-checklist-mentenabilitate)
7. [Checklist Monitorizare & Logging](#7-checklist-monitorizare--logging)
8. [Probleme Comune si Solutii](#8-probleme-comune-si-solutii)
9. [Scoring si Prioritizare](#9-scoring-si-prioritizare)

---

## 1. Rezumat Executiv

### Scop
Acest document defineste standardele de audit pentru toate workflow-urile n8n din organizatie, identifica riscurile comune si propune solutii concrete de imbunatatire.

### Domenii Evaluate
| Domeniu | Importanta | Nota Initiala |
|---------|-----------|--------------|
| Securitate | CRITICA | TBD |
| Performanta | INALTA | TBD |
| Error Handling | INALTA | TBD |
| Mentenabilitate | MEDIE | TBD |
| Monitorizare | MEDIE | TBD |

---

## 2. Categorii de Audit

### 2.1 Tipuri de noduri utilizate frecvent (risc)

| Nod | Risc | Observatii |
|-----|------|-----------|
| `HTTP Request` | INALT | Fara timeout = blocare infinita |
| `Execute Command` | CRITIC | Permite RCE daca input-ul nu e sanitizat |
| `Code` (JS) | INALT | Cod arbitrar, greu de auditat |
| `Webhook` | MEDIU | Fara autentificare = expus public |
| `Function` | INALT | Similar cu Code node |
| `Set` | SCAZUT | Risc minim |
| `IF` | SCAZUT | Risc minim |
| `Merge` | SCAZUT | Risc minim |

### 2.2 Integrari cu risc ridicat
- **Baze de date** (MySQL, PostgreSQL, MongoDB): SQL Injection potential
- **Email** (Gmail, SMTP): Spam/phishing daca triggerul e compromis
- **Slack/Teams**: Exfiltrare date sensibile
- **AWS/GCP/Azure**: Costuri necontrolate, expunere resurse cloud
- **Stripe/PayPal**: Frauda financiara

---

## 3. Checklist Securitate

### 3.1 Credentials Management

- [ ] **SEC-01** Toate credentialele sunt stocate in n8n Credentials Store, NU hardcodate in noduri
- [ ] **SEC-02** Credentialele respecta principiul Least Privilege (permisiuni minime necesare)
- [ ] **SEC-03** Credentialele expira periodic si sunt rotate (max 90 zile recomandat)
- [ ] **SEC-04** Nu exista credentiale in variabile de environment expuse in workflow
- [ ] **SEC-05** API keys nu apar in log-uri sau output-uri de noduri

### 3.2 Webhook Security

- [ ] **SEC-06** Toate webhook-urile au autentificare activata (Header Auth / Basic Auth / JWT)
- [ ] **SEC-07** Webhook URLs nu sunt partajate in cod sursa sau documentatie publica
- [ ] **SEC-08** Webhook-urile valideaza originea request-ului (IP whitelist sau HMAC signature)
- [ ] **SEC-09** Rate limiting configurat pe webhook-uri externe
- [ ] **SEC-10** Payload-ul webhook este validat inainte de procesare

### 3.3 Input Validation & Sanitization

- [ ] **SEC-11** Orice input extern (webhook, form, API) este validat cu Schema Validation
- [ ] **SEC-12** Nodurile `Execute Command` nu folosesc input extern direct
- [ ] **SEC-13** Query-urile SQL folosesc parametri (prepared statements), nu string concatenation
- [ ] **SEC-14** HTML/JS din input extern este escaped inainte de a fi afisat

### 3.4 Data Protection

- [ ] **SEC-15** Date PII (nume, email, CNP) sunt mascate in log-uri
- [ ] **SEC-16** Date sensibile nu sunt trimise in URL params (GET requests)
- [ ] **SEC-17** Comunicatia cu servicii externe foloseste HTTPS/TLS
- [ ] **SEC-18** Date sensibile nu sunt stocate in variabile globale n8n

---

## 4. Checklist Performanta

### 4.1 Gestionarea volumului de date

- [ ] **PERF-01** Workflow-urile nu proceseaza mai mult de 1000 itemi fara paginare
- [ ] **PERF-02** Nodurile de loop (`SplitInBatches`) sunt configurate cu batch size optim (50-200)
- [ ] **PERF-03** Apelurile API in loop au delay configurat pentru a evita rate limiting
- [ ] **PERF-04** Datele inutile sunt sterse cu `Set` node inainte de pasii urmatori
- [ ] **PERF-05** Nu se descarca fisiere mari (>10MB) in memorie fara necesitate

### 4.2 Timeout si Concurenta

- [ ] **PERF-06** Toate nodurile `HTTP Request` au timeout configurat (max 30s recomandat)
- [ ] **PERF-07** Workflow-urile cu executii lungi au timeout global setat
- [ ] **PERF-08** Workflow-urile paralele nu depasesc limita de concurenta a serverului n8n
- [ ] **PERF-09** Sub-workflow-urile sunt folosite pentru logica repetitiva (DRY principle)

### 4.3 Baze de Date

- [ ] **PERF-10** Query-urile SELECT au `LIMIT` setat intotdeauna
- [ ] **PERF-11** Nu se fac N+1 query-uri (un query per item in loop)
- [ ] **PERF-12** Indexurile necesare exista pe coloanele filtrate frecvent
- [ ] **PERF-13** Tranzactiile sunt folosite pentru operatii multiple corelate

---

## 5. Checklist Fiabilitate & Error Handling

### 5.1 Error Handling Global

- [ ] **ERR-01** Fiecare workflow are un nod de error handling conectat (Error Trigger)
- [ ] **ERR-02** Erorile critice trimit notificari (Slack, email, PagerDuty)
- [ ] **ERR-03** Workflow-ul are retry logic pentru operatii tranzitorii (HTTP, DB)
- [ ] **ERR-04** Erorile sunt logate cu context suficient (workflow ID, node name, timestamp)

### 5.2 Idempotenta

- [ ] **ERR-05** Workflow-urile pot fi reexecutate fara efecte secundare duplicate
- [ ] **ERR-06** Insertiile in baza de date folosesc `INSERT OR IGNORE` / `UPSERT`
- [ ] **ERR-07** Platile/tranzactiile financiare verifica duplicatele inainte de procesare

### 5.3 Dependente Externe

- [ ] **ERR-08** Workflow-urile au comportament definit cand un serviciu extern e down
- [ ] **ERR-09** Fallback logic exista pentru API-uri critice
- [ ] **ERR-10** Dead Letter Queue configurat pentru mesaje neprocessabile

### 5.4 Testare

- [ ] **ERR-11** Fiecare workflow are date de test (Test Data) configurate
- [ ] **ERR-12** Scenariile de eroare sunt testate explicit
- [ ] **ERR-13** Workflow-urile sunt testate dupa fiecare modificare inainte de activare

---

## 6. Checklist Mentenabilitate

### 6.1 Documentatie

- [ ] **MAINT-01** Fiecare workflow are un nume descriptiv (nu "My Workflow" sau "Test")
- [ ] **MAINT-02** Workflow-ul are o descriere clara a scopului si triggerului
- [ ] **MAINT-03** Nodurile complexe au note/comentarii explicative
- [ ] **MAINT-04** Versiunea si autorul sunt documentate in notele workflow-ului
- [ ] **MAINT-05** Dependentele de alte workflow-uri sunt documentate

### 6.2 Organizare

- [ ] **MAINT-06** Workflow-urile sunt grupate in foldere logice (pe domeniu/echipa)
- [ ] **MAINT-07** Naming convention consistenta pentru toate workflow-urile
- [ ] **MAINT-08** Tags relevante aplicate pe fiecare workflow
- [ ] **MAINT-09** Workflow-urile inactive sunt dezactivate sau sterse
- [ ] **MAINT-10** Nodurile au nume descriptive (nu "HTTP Request" ci "Fetch User Data from CRM")

### 6.3 Modularitate

- [ ] **MAINT-11** Logica repetitiva este extrasita in sub-workflow-uri reutilizabile
- [ ] **MAINT-12** Workflow-urile nu depasesc 50 de noduri (semn de complexitate excesiva)
- [ ] **MAINT-13** Variabilele globale sunt folosite pentru configuratii partajate

---

## 7. Checklist Monitorizare & Logging

- [ ] **MON-01** n8n este configurat cu retention policy pentru executii (max 30 zile)
- [ ] **MON-02** Executiile esuate sunt monitorizate cu alerte automate
- [ ] **MON-03** Durata executiilor este monitorizata (alerta daca depaseste threshold)
- [ ] **MON-04** Un dashboard exista pentru starea tuturor workflow-urilor active
- [ ] **MON-05** Log-urile sunt centralizate (ELK, Grafana Loki, CloudWatch)
- [ ] **MON-06** Metrici de business sunt colectate (ex: nr facturi procesate/zi)

---

## 8. Probleme Comune si Solutii

### Problema 1: Workflow se blocheaza pe HTTP Request

**Simptom:** Executia ruleaza la infinit, nu se termina.
**Cauza:** Timeout nefinit pe HTTP Request node.
**Solutie:**
```
HTTP Request Node → Options → Timeout: 30000 (ms)
Activati "Continue on Fail" pentru a gestiona timeout-ul
```

---

### Problema 2: Date sensibile in log-uri

**Simptom:** Parole, API keys vizibile in executiile salvate.
**Cauza:** Logarea datelor intermediare fara filtrare.
**Solutie:**
```javascript
// In Code Node - mascare date sensibile
const sanitized = { ...items[0].json };
delete sanitized.password;
delete sanitized.apiKey;
sanitized.email = sanitized.email.replace(/(?<=.).(?=[^@]*@)/g, '*');
return [{ json: sanitized }];
```

---

### Problema 3: Webhook fara autentificare

**Simptom:** Oricine cunoaste URL-ul poate triggera workflow-ul.
**Cauza:** Webhook configurat cu Authentication: None.
**Solutie:**
```
Webhook Node → Authentication → Header Auth
Header Name: X-Webhook-Secret
Header Value: {{ $env.WEBHOOK_SECRET }}
```

---

### Problema 4: Loop infinit sau prea lent

**Simptom:** Procesarea a 10.000 de itemi dureaza ore.
**Cauza:** Procesare item cu item fara batching.
**Solutie:**
```
Adaugati SplitInBatches node cu Batch Size: 100
Adaugati Wait node cu 1s intre batches (rate limiting)
```

---

### Problema 5: Workflow-uri duplicate actionate de mai multe ori

**Simptom:** Comenzi procesate de mai multe ori, email-uri duplicate trimise.
**Cauza:** Lipsa idempotency check.
**Solutie:**
```sql
-- In SQL node, folositi UPSERT in loc de INSERT
INSERT INTO processed_orders (order_id, processed_at)
VALUES ({{ $json.orderId }}, NOW())
ON CONFLICT (order_id) DO NOTHING;
```

---

### Problema 6: Niciun error handling

**Simptom:** Workflow-ul esueaza silentios, nimeni nu stie.
**Cauza:** Lipsa Error Workflow configurat.
**Solutie:**
```
1. Creati un workflow "Error Handler Global"
2. In Settings → Error Workflow → selectati workflow-ul creat
3. In Error Handler: notificare Slack + log in DB
```

---

### Problema 7: Credentiale hardcodate

**Simptom:** API keys vizibile direct in configuratia nodului.
**Cauza:** Copy-paste rapid fara folosirea Credentials Store.
**Solutie:**
```
1. n8n Settings → Credentials → New Credential
2. Selectati tipul potrivit (HTTP Header Auth, API Key, etc.)
3. In nod: selectati credential salvat in loc de a tasta manual
```

---

## 9. Scoring si Prioritizare

### Matricea de Prioritizare

```
IMPACT
  ^
  |  [SEC-06] [SEC-11]    [SEC-01]
H |  Webhook auth         Credentials
  |                       store
  |     [ERR-01]          [PERF-06]
  |     Error Handler     HTTP Timeout
  |
M |  [MAINT-01]      [MON-02]
  |  Naming          Alerting
  |
L |              [MAINT-06]
  |              Organizare
  +-------------------------> EFORT
       Scazut    Mediu    Inalt
```

### Top 10 Imbunatatiri Prioritare

| Prioritate | Item | Impact | Efort | ROI |
|-----------|------|--------|-------|-----|
| 1 | SEC-01: Credentials Store | CRITIC | Scazut | MAXIM |
| 2 | ERR-01: Error Handler global | INALT | Scazut | INALT |
| 3 | SEC-06: Webhook auth | CRITIC | Scazut | INALT |
| 4 | PERF-06: HTTP Timeout | INALT | Minim | INALT |
| 5 | ERR-05: Idempotency | INALT | Mediu | INALT |
| 6 | MON-02: Alerte esecuri | INALT | Mediu | INALT |
| 7 | SEC-11: Input Validation | CRITIC | Mediu | INALT |
| 8 | MAINT-10: Naming noduri | MEDIU | Minim | MEDIU |
| 9 | PERF-01: Paginare date | INALT | Mediu | MEDIU |
| 10 | MAINT-11: Sub-workflow-uri | MEDIU | Inalt | MEDIU |
