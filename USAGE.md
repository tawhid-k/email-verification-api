# How to Use the Email Verification System

## Step 1: Setup (First Time Only)

### Activate Virtual Environment

**macOS/Linux:**
```bash
cd /Users/khondakartawhid/Desktop/EmailVerification
source venv/bin/activate
```

**Windows:**
```bash
cd C:\path\to\EmailVerification
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt.

### Install Dependencies (if not already done)
```bash
pip install -r requirements.txt
```

### Start Redis (Optional but Recommended)

**macOS:**
```bash
brew install redis
brew services start redis
```

**Linux:**
```bash
sudo apt-get install redis-server
sudo systemctl start redis
```

**Note:** The system works without Redis, but caching and rate limiting won't be available.

---

## Step 2: Start the API Server

```bash
# Make sure venv is activated (you should see (venv) in prompt)
python main.py
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

The API is now running at `http://localhost:8000`

---

## Step 3: Use the API

### Option A: Using cURL (Command Line)

#### Verify a Single Email
```bash
curl -X POST "http://localhost:8000/verify?email=test@example.com"
```

#### Verify Multiple Emails (Batch)
```bash
curl -X POST "http://localhost:8000/verify/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "emails": [
      "test@example.com",
      "admin@company.com",
      "invalid@fake-domain-xyz.com"
    ]
  }'
```

#### Check API Health
```bash
curl http://localhost:8000/health
```

### Option B: Using Python Script

Run the test script:
```bash
# In a new terminal (keep the server running in the first one)
source venv/bin/activate
python test_example.py
```

### Option C: Using Browser/Postman

1. **Interactive API Docs:** Open `http://localhost:8000/docs` in your browser
   - This is Swagger UI - you can test all endpoints directly!

2. **Alternative Docs:** `http://localhost:8000/redoc`

3. **Health Check:** `http://localhost:8000/health`

### Option D: Using Python Code

```python
import requests

# Verify single email
response = requests.post(
    "http://localhost:8000/verify",
    params={"email": "test@example.com"}
)
result = response.json()
print(f"Status: {result['status']}")
print(f"Confidence: {result['confidence']}")

# Verify batch
response = requests.post(
    "http://localhost:8000/verify/batch",
    json={"emails": ["test@example.com", "admin@company.com"]}
)
results = response.json()
for r in results['results']:
    print(f"{r['email']}: {r['status']} ({r['confidence']:.2f})")
```

---

## Understanding the Response

### Example Response:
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
    "SMTP validation passed"
  ]
}
```

### Status Values:
- **`safe`**: High confidence (≥0.8) - Email appears valid
- **`risky`**: Medium confidence (0.5-0.8) or role-based email
- **`invalid`**: Low confidence (<0.5), syntax error, no MX, or disposable domain

### Confidence Score:
- Range: `0.0` to `1.0`
- Higher = more likely to be valid
- Based on multiple signals (syntax, DNS, SMTP, etc.)

---

## Quick Examples

### Example 1: Check if email is valid
```bash
curl -X POST "http://localhost:8000/verify?email=user@gmail.com"
```

### Example 2: Verify multiple emails at once
```bash
curl -X POST "http://localhost:8000/verify/batch" \
  -H "Content-Type: application/json" \
  -d '{"emails": ["test@example.com", "admin@company.com"]}'
```

### Example 3: Check API status
```bash
curl http://localhost:8000/health
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'fastapi'"
**Solution:** Activate the virtual environment first:
```bash
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate  # Windows
```

### "Connection refused" when testing
**Solution:** Make sure the server is running:
```bash
python main.py
```

### Redis connection warnings
**Solution:** This is normal if Redis isn't installed. The system works without it, just without caching.

### Port 8000 already in use
**Solution:** Change the port in `config.py` or stop the other service using port 8000.

---

## Development Mode

For development with auto-reload on code changes:

```bash
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Next Steps

1. **View API Documentation:** Open `http://localhost:8000/docs`
2. **Test with your own emails:** Use the examples above
3. **Integrate into your app:** Use the Python requests example
4. **Configure settings:** Edit `config.py` for custom timeouts, rate limits, etc.
