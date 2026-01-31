# System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      API Gateway (FastAPI)                   │
│  - /verify (single)                                          │
│  - /verify/batch (multiple)                                  │
│  - /health                                                   │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────▼───────────────┐
        │  Verification Orchestrator    │
        │  - Coordinates pipeline        │
        │  - Manages flow                │
        └───────────────┬───────────────┘
                        │
        ┌───────────────┴───────────────┐
        │                                 │
┌───────▼────────┐              ┌────────▼────────┐
│ Syntax Layer   │              │  DNS Worker     │
│ - RFC validation│              │  - MX records   │
│ - Normalization │              │  - SPF/DMARC    │
│ - Role detection│              │  - A/AAAA       │
└────────────────┘              └────────┬────────┘
                                         │
                        ┌────────────────┴────────────────┐
                        │                                  │
                ┌───────▼────────┐              ┌─────────▼─────────┐
                │  SMTP Worker    │              │  Cache (Redis)    │
                │  - Handshake    │              │  - DNS results    │
                │  - Catch-all    │              │  - Catch-all      │
                │  - Safe probing │              │  - Rate limits    │
                └────────────────┘              └────────────────────┘
                        │
                ┌───────▼────────┐
                │ Scoring Engine  │
                │ - Confidence    │
                │ - Status        │
                │ - Reasons       │
                └─────────────────┘
```

## Component Details

### 1. API Gateway (FastAPI)
- **Purpose**: HTTP interface for verification requests
- **Endpoints**:
  - `POST /verify?email=...` - Single email verification
  - `POST /verify/batch` - Batch verification (up to 100)
  - `GET /health` - Health check with Redis status
- **Features**: CORS, async request handling, error handling

### 2. Verification Orchestrator
- **Purpose**: Coordinates the entire verification pipeline
- **Responsibilities**:
  - Invokes each verification layer in sequence
  - Manages caching decisions
  - Enforces rate limiting
  - Aggregates signals from all layers
  - Returns final result

### 3. Syntax & Normalization Layer
- **Input**: Raw email string
- **Output**: `syntax_valid`, normalized email
- **Features**:
  - RFC 5322 compliance
  - IDNA/punycode handling
  - Case normalization
  - Role-based detection (admin@, info@, etc.)

### 4. Disposable Email Detector
- **Input**: Domain
- **Output**: `disposable: true/false`
- **Methods**:
  - Known domain list
  - Pattern matching (temp*, disposable*, etc.)

### 5. DNS Worker
- **Input**: Domain
- **Output**: DNS health signals
- **Checks**:
  - MX records (existence, priority)
  - A/AAAA records
  - SPF (TXT records)
  - DMARC (_dmarc subdomain)
- **Caching**: Results cached for 1 hour (configurable)

### 6. SMTP Worker Pool
- **Input**: Email, MX host
- **Output**: `smtp_status: pass|soft_fail|unknown`
- **Safety Features**:
  - Skips major providers (Gmail, Outlook, Yahoo)
  - Rate limit checking before probing
  - Proper HELO hostname
  - MAIL FROM with aligned domain
  - Single RCPT TO (no enumeration)
  - No DATA command
  - Early disconnect
  - TLS when available

### 7. Catch-All Detection
- **Input**: Domain, MX host
- **Output**: `catch_all: true/false/unknown`
- **Method**: Test random non-existent email once per domain
- **Caching**: Results cached for 24 hours
- **Rate Limiting**: Only one check per domain per day

### 8. Scoring Engine
- **Input**: All verification signals
- **Output**: `confidence: 0.0-1.0`, `status: safe|risky|invalid`, `reasons`
- **Algorithm**: Weighted sum of signals
- **Weights**:
  - Syntax: +0.15
  - MX: +0.20
  - SMTP pass: +0.25
  - Catch-all: +0.10
  - SPF: +0.10
  - DMARC: +0.10
  - Role-based: -0.10
  - Disposable: -0.30

### 9. Cache Layer (Redis)
- **Purpose**: Reduce DNS queries and SMTP probes
- **Keys**:
  - `dns_health:{domain}` - TTL: 1 hour
  - `catchall:{domain}` - TTL: 24 hours
  - `mx:{domain}` - TTL: 1 hour
- **Benefits**: Faster responses, reduced server load

### 10. Rate Limiter (Redis)
- **Purpose**: Prevent IP blacklisting and abuse
- **Limits**:
  - Per domain: 10 requests/60s
  - Per MX host: 10 requests/60s
  - Per IP: 100 requests/60s
- **Keys**:
  - `rate_limit:domain:{domain}` - Window: 60s
  - `rate_limit:mx:{mx_host}` - Window: 60s
  - `rate_limit:ip:{ip}` - Window: 60s
  - `rate_limited:domain:{domain}` - TTL: 1 hour (blacklist)

## Data Flow

```
1. Request arrives at API Gateway
   ↓
2. Orchestrator receives email
   ↓
3. Syntax validation → normalized email
   ↓
4. Disposable check → disposable flag
   ↓
5. Role-based check → role_based flag
   ↓
6. DNS check (cached) → mx, spf, dmarc flags
   ↓
7. If MX exists:
   ├─→ Check catch-all (cached, once per domain)
   └─→ SMTP validation (if safe to probe)
   ↓
8. Scoring engine calculates confidence
   ↓
9. Return VerificationResult
```

## Safety Mechanisms

### Anti-Blocking Strategy

1. **Major Provider Protection**
   - Gmail, Outlook, Yahoo skipped for SMTP probing
   - Configurable list in `config.py`

2. **Rate Limiting**
   - Domain-based: Prevents hammering single domain
   - MX-based: Prevents hammering single mail server
   - IP-based: Prevents overall abuse

3. **Caching**
   - DNS results cached (1 hour)
   - Catch-all status cached (24 hours)
   - Reduces redundant queries

4. **Proper SMTP Behavior**
   - Valid HELO hostname
   - Aligned MAIL FROM domain
   - No DATA command
   - Early disconnect
   - Respects graylisting (450/451 responses)

5. **Adaptive Throttling**
   - Backs off on 421 (service unavailable)
   - Respects 450 (temporarily unavailable)
   - Marks domains as rate-limited on errors

## Scalability Considerations

1. **Stateless Workers**: API workers are stateless, can scale horizontally
2. **Redis Centralization**: Shared cache and rate limiting
3. **Async Processing**: FastAPI async endpoints
4. **Connection Pooling**: DNS resolver and Redis connection pooling
5. **Batch Processing**: Efficient batch verification endpoint

## Monitoring Points

- API response times
- Redis connection health
- DNS query success rate
- SMTP probe success rate
- Rate limit hit rate
- Cache hit rate
- Error rates by type

## Future Enhancements

1. **IP Reputation Tracking**: Track IP health per domain
2. **Sticky IPs**: Assign specific IPs to domains
3. **IP Warm-up**: Gradual increase in sending volume
4. **Machine Learning**: Learn from historical verification results
5. **Webhook Support**: Async verification with callbacks
6. **API Authentication**: API keys for rate limiting per customer
