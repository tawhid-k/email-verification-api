"""Data models for email verification system."""
from typing import Optional, Dict, Literal, Any
from pydantic import BaseModel, EmailStr, Field


class VerificationSignals(BaseModel):
    """Structured signals from verification pipeline."""
    syntax: bool = False
    mx: bool = False
    smtp: Literal["pass", "soft_fail", "invalid", "unknown"] = "unknown"
    catch_all: Optional[bool] = None
    role_based: bool = False
    disposable: bool = False
    spf: bool = False
    dmarc: bool = False
    dns_health: Optional[Dict[str, Any]] = None


class VerificationResult(BaseModel):
    """Final verification result with confidence score."""
    email: str
    status: Literal["safe", "risky", "invalid"] = "risky"
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    signals: VerificationSignals
    reasons: list[str] = Field(default_factory=list)


class BatchVerificationRequest(BaseModel):
    """Request model for batch verification."""
    emails: list[EmailStr] = Field(..., min_items=1, max_items=100)


class BatchVerificationResponse(BaseModel):
    """Response model for batch verification."""
    results: list[VerificationResult]
    processed: int
    errors: Optional[list[Dict[str, str]]] = None
