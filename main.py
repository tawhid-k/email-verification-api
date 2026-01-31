"""FastAPI application for email verification API."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import redis.asyncio as redis
from typing import List

from models import (
    VerificationResult,
    VerificationSignals,
    BatchVerificationRequest,
    BatchVerificationResponse
)
from verification_orchestrator import VerificationOrchestrator
from config import config


# Global Redis client
redis_client = None
orchestrator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    global redis_client, orchestrator
    
    # Startup
    try:
        redis_client = await redis.from_url(
            f"redis://{config.REDIS_HOST}:{config.REDIS_PORT}/{config.REDIS_DB}",
            encoding="utf-8",
            decode_responses=False
        )
        # Test connection
        await redis_client.ping()
    except Exception as e:
        print(f"Warning: Redis connection failed: {e}. Running without cache/rate limiting.")
        redis_client = None
    
    # Create sync Redis client for orchestrator
    sync_redis = None
    if redis_client:
        try:
            import redis as sync_redis_module
            sync_redis = sync_redis_module.Redis(
                host=config.REDIS_HOST,
                port=config.REDIS_PORT,
                db=config.REDIS_DB,
                decode_responses=False
            )
        except Exception:
            sync_redis = None
    
    orchestrator = VerificationOrchestrator(redis_client=sync_redis)
    
    yield
    
    # Shutdown
    if redis_client:
        await redis_client.close()
    if sync_redis:
        sync_redis.close()


app = FastAPI(
    title="Email Verification API",
    description="Production-grade email verification service with confidence scoring",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Email Verification API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Detailed health check."""
    redis_status = "connected" if redis_client else "disconnected"
    
    return {
        "status": "healthy",
        "redis": redis_status,
        "config": {
            "max_workers": config.MAX_WORKERS,
            "smtp_timeout": config.SMTP_TIMEOUT,
            "dns_timeout": config.DNS_TIMEOUT,
        }
    }


@app.post("/verify", response_model=VerificationResult)
async def verify_email(email: str):
    """
    Verify a single email address.
    
    Args:
        email: Email address to verify
        
    Returns:
        VerificationResult with confidence score and signals
    """
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    
    try:
        result = orchestrator.verify(email)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification error: {str(e)}")


@app.post("/verify/batch", response_model=BatchVerificationResponse)
async def verify_batch(request: BatchVerificationRequest):
    """
    Verify multiple email addresses in batch.
    
    Args:
        request: BatchVerificationRequest with list of emails
        
    Returns:
        BatchVerificationResponse with results for all emails
    """
    if not request.emails:
        raise HTTPException(status_code=400, detail="At least one email is required")
    
    if len(request.emails) > 100:
        raise HTTPException(status_code=400, detail="Maximum 100 emails per batch")
    
    results = []
    errors = []
    
    for email in request.emails:
        try:
            result = orchestrator.verify(email)
            results.append(result)
        except Exception as e:
            errors.append({
                "email": email,
                "error": str(e)
            })
            # Still add a result with error status
            results.append(VerificationResult(
                email=email,
                status="invalid",
                confidence=0.0,
                signals=VerificationSignals(),
                reasons=[f"Error: {str(e)}"]
            ))
    
    return BatchVerificationResponse(
        results=results,
        processed=len(results),
        errors=errors if errors else None
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        log_level=config.LOG_LEVEL.lower()
    )
