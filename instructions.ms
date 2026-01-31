# MASTER PROMPT — EMAIL VERIFICATION SYSTEM (PRO‑GRADE)

You are a **senior backend engineer and email infrastructure expert**.

Your task is to **design and implement a production‑grade email verification service** that provides **confidence‑based verification**, not binary guarantees.

This system **must not** aggressively probe mail servers or perform behavior that could lead to IP blacklisting.

---

## 🎯 Core Objective

Build an email verification API that:

* Accepts one or many email addresses
* Returns a **confidence score** and **structured signals**
* Mimics real mail server behavior
* Operates safely at scale
* Is extensible for future intelligence signals

---

## 🚫 Hard Constraints (NON‑NEGOTIABLE)

1. **Do NOT send real emails**
2. **Do NOT brute‑force SMTP RCPT checks**
3. **Do NOT rotate random proxies per request**
4. **Do NOT label emails as strictly “valid / invalid”**
5. **Do NOT probe Gmail / Outlook / Yahoo aggressively**
6. **Do NOT violate RFC‑compliant SMTP flow**

---

## 🧩 Verification Pipeline (MUST IMPLEMENT ALL)

### 1️⃣ Syntax & Normalization Layer

* RFC‑compliant syntax validation
* IDNA / punycode handling
* Case normalization
* Optional plus‑address normalization (configurable)
* Output: `syntax_valid: true|false`

---

### 2️⃣ Disposable Email Detection

* Detect known temporary/disposable domains
* Domain reputation heuristics (short TTL, high churn)
* Output: `disposable: true|false`

---

### 3️⃣ DNS & Domain Health Checks

* MX record existence
* MX priority sanity
* A / AAAA resolution
* SPF presence
* DMARC presence
* Cache DNS results aggressively
* Output structured DNS signals

---

### 4️⃣ Role‑Based Email Detection

* Detect role accounts (`admin@`, `info@`, `support@`)
* Mark as risky, not invalid

---

### 5️⃣ Catch‑All Detection (Careful Implementation)

* Test randomized mailbox once per domain
* Cache catch‑all status with long TTL
* Respect domain rate limits
* Output: `catch_all: true|false|unknown`

---

### 6️⃣ SMTP Handshake Validation (STRICT RULES)

Perform SMTP probing **only if ALL conditions pass**:

* Domain is not major provider (Gmail, Outlook, Yahoo)
* Domain is not rate‑limited
* IP reputation is healthy

SMTP behavior:

* Proper HELO hostname
* Valid PTR (reverse DNS)
* MAIL FROM domain aligned
* RCPT TO once per domain
* NO DATA command
* Early disconnect
* TLS when available

Handle:

* `250`, `450`, `451`, `421` correctly
* Backoff + retry strategy
* Never enumerate users

Output: `smtp_status: pass | soft_fail | unknown`

---

## 🧠 Intelligence & Scoring Layer

### MUST implement a scoring engine:

* Combine all signals into:

  * `status: safe | risky | invalid`
  * `confidence: 0.0 – 1.0`
* Store **why** the score was given

Example output:

```json
{
  "email": "john@acme.com",
  "status": "risky",
  "confidence": 0.81,
  "signals": {
    "syntax": true,
    "mx": true,
    "smtp": "unknown",
    "catch_all": true,
    "role_based": false,
    "disposable": false,
    "spf": true,
    "dmarc": false
  }
}
```

---

## 🌐 Anti‑Blocking Strategy (MANDATORY)

### IP Strategy

* Use a small pool of reputable IPs
* Sticky IPs per MX domain
* Domain‑based routing
* IP warm‑up logic

### Rate Limiting

* Per domain
* Per MX hostname
* Per IP
* Adaptive throttling based on SMTP responses

### Behavior Mimicry

* SMTP flow identical to Postfix / Exim
* Valid HELO
* Proper connection timing
* Respect graylisting

---

## 🏗 Architecture Requirements

Implement these components:

* API Gateway
* Verification Orchestrator
* DNS Worker
* SMTP Worker Pool
* Rate Limiter (Redis)
* Domain Intelligence Cache
* IP Reputation Tracker
* Scoring Engine

Use:

* Redis for rate limits, caching, TTLs
* Stateless API workers
* Async job processing

---

## 🔒 Legal & Ethical Safeguards

* Add Acceptable Use Policy notes
* Add safeguards against enumeration
* Limit bulk verification abuse
* Log probing volume per customer

---

## 🚀 Deliverables

1. System architecture diagram (text or ASCII)
2. Step‑by‑step implementation plan
3. Data models
4. API spec
5. SMTP probing pseudocode
6. Scoring algorithm explanation
7. Safe defaults for production

---

## 🧠 Design Philosophy

* Prefer **passive intelligence over aggressive probing**
* Prefer **confidence scoring over promises**
* Prefer **slow & quiet** over fast & loud
* System must scale safely

---

## 🛑 Stop Conditions

If any requested behavior risks:

* IP blacklisting
* SMTP abuse
* Enumeration

You must **refuse and propose a safer alternative**.

---

## 🧩 Execution Rules

* Build incrementally
* Explain decisions briefly
* Default to production‑safe choices
* Ask clarification only if absolutely necessary

---

### Final Note

This system should resemble how **real email verification SaaS platforms operate internally**, not hobby scripts.
