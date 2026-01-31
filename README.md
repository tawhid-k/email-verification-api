# Email Verification System

Production-grade email verification API that provides confidence-based verification with structured signals.

## Quick Start

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start Redis (optional but recommended)
# macOS: brew install redis && brew services start redis
# Linux: sudo apt-get install redis-server && sudo systemctl start redis
# Or use Docker: docker run -d -p 6379:6379 redis:alpine

# Run the API
python main.py
```

## Features

- ✅ RFC-compliant syntax validation
- ✅ Disposable email detection
- ✅ DNS health checks (MX, SPF, DMARC)
- ✅ Role-based email detection
- ✅ Safe SMTP handshake validation
- ✅ Catch-all domain detection
- ✅ Confidence scoring (0.0 - 1.0)
- ✅ Rate limiting and caching (Redis)
- ✅ Batch verification support
- ✅ Production-safe defaults

## Architecture

```
┌─────────────┐
│  API Layer  │  FastAPI endpoints
└──────┬──────┘
       │
┌──────▼──────────────────┐
│ Verification Orchestrator│  Coordinates pipeline
└──────┬──────────────────┘
       │
       ├──► Syntax Validator
       ├──► Disposable Detector
       ├──► DNS Checker
       ├──► SMTP Validator
       ├──► Scoring Engine
       ├──► Cache (Redis)
       └──► Rate Limiter (Redis)
```

## Installation

This project uses a **Python virtual environment** to isolate dependencies and avoid installing packages globally.

### Step 1: Create Virtual Environment

**macOS/Linux:**
```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Or use the automated setup script
chmod +x setup_venv.sh
./setup_venv.sh
source venv/bin/activate
```

**Windows:**
```bash
# Create virtual environment
python -m venv venv

# Activate it
venv\Scripts\activate

# Or use the automated setup script
setup_venv.bat
```

### Step 2: Install Dependencies

```bash
# Make sure virtual environment is activated
# (You should see (venv) in your terminal prompt)

# Upgrade pip
pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt
```

### Step 3: Set Up Redis (Optional but Recommended)

Redis is used for caching and rate limiting. The system works without it, but performance will be better with Redis.

**Option A: Install Redis locally**

**macOS:**
```bash
brew install redis
brew services start redis
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

**Windows:**
Download and install from: https://redis.io/download

**Option B: Use Docker for Redis only** (if you have Docker)
```bash
docker run -d -p 6379:6379 redis:alpine
```

**Note:** If Redis is not available, the system will run without caching and rate limiting.

## Usage

### Start the API Server

```bash
# Make sure virtual environment is activated
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Start the API server
python main.py
```

The API will be available at `http://localhost:8000`

### Development Mode (Auto-reload)

For development with automatic reload on code changes:

```bash
# Make sure venv is activated
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Run with auto-reload
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Configure Environment (Optional)

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your settings
# Default values work fine for local development
```

### Deactivate Virtual Environment

When you're done working:

```bash
deactivate
```

### API Endpoints

#### Verify Single Email

```bash
curl -X POST "http://localhost:8000/verify?email=test@example.com"
```

Response:
```json
{
  "email": "test@example.com",
  "status": "safe",
  "confidence": 0.85,
  "signals": {
    "syntax": true,
    "mx": true,
    "smtp": "pass",
    "catch_all": false,
    "role_based": false,
    "disposable": false,
    "spf": true,
    "dmarc": true
  },
  "reasons": [
    "Valid email syntax",
    "Domain has MX records",
    "SMTP validation passed",
    "Domain is not catch-all",
    "Domain has SPF record",
    "Domain has DMARC record"
  ]
}
```

#### Batch Verification

```bash
curl -X POST "http://localhost:8000/verify/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "emails": [
      "test@example.com",
      "invalid@nonexistent.xyz",
      "admin@company.com"
    ]
  }'
```

#### Health Check

```bash
curl http://localhost:8000/health
```

## Status Values

- **safe**: High confidence (≥0.8), email appears valid
- **risky**: Medium confidence (0.5-0.8) or role-based email
- **invalid**: Low confidence (<0.5), syntax error, no MX, or disposable

## Safety Features

### Anti-Blocking Strategy

- **Major Provider Protection**: Gmail, Outlook, Yahoo are skipped for aggressive SMTP probing
- **Rate Limiting**: Per-domain, per-MX, and per-IP limits
- **Caching**: DNS and catch-all results cached to reduce queries
- **Proper SMTP Flow**: RFC-compliant HELO, MAIL FROM, RCPT TO (no DATA)
- **Early Disconnect**: No QUIT command, immediate disconnect after RCPT TO

### Rate Limits (Default)

- Per domain: 10 requests per 60 seconds
- Per IP: 100 requests per 60 seconds
- Configurable via environment variables

## Configuration

Key configuration options in `config.py` or environment variables:

- `REDIS_HOST`, `REDIS_PORT`: Redis connection
- `SMTP_TIMEOUT`: SMTP connection timeout (default: 10s)
- `DNS_TIMEOUT`: DNS query timeout (default: 5s)
- `RATE_LIMIT_PER_DOMAIN`: Domain rate limit (default: 10)
- `CACHE_TTL_DNS`: DNS cache TTL (default: 3600s)
- `CACHE_TTL_CATCHALL`: Catch-all cache TTL (default: 86400s)

## Scoring Algorithm

Confidence score is calculated from weighted signals:

- Syntax: +0.15
- MX records: +0.20
- SMTP pass: +0.25
- Catch-all: +0.10
- SPF: +0.10
- DMARC: +0.10
- Role-based: -0.10
- Disposable: -0.30

Final score is clamped to [0.0, 1.0].

## Legal & Ethical Safeguards

- ✅ No real emails sent
- ✅ No user enumeration
- ✅ Respects rate limits
- ✅ Proper SMTP behavior
- ✅ Acceptable Use Policy recommended for production

## Production Deployment

1. Use a reverse proxy (nginx, Traefik)
2. Enable HTTPS/TLS
3. Set up proper Redis persistence
4. Configure monitoring and logging
5. Set up IP warm-up for SMTP
6. Review and adjust rate limits
7. Add authentication/API keys
8. Implement request logging

## Development

Run with auto-reload for faster development:

```bash
# Activate virtual environment first
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Run with auto-reload
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

View API documentation:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## License

See LICENSE file for details.
