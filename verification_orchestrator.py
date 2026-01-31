"""Main verification orchestrator."""
from typing import Optional
from models import VerificationResult, VerificationSignals
from syntax_validator import SyntaxValidator
from disposable_detector import DisposableEmailDetector
from dns_checker import DNSChecker
from smtp_validator import SMTPValidator
from scoring_engine import ScoringEngine
from cache import SyncCache
from rate_limiter import SyncRateLimiter
from config import config


class VerificationOrchestrator:
    """Orchestrates the entire verification pipeline."""
    
    def __init__(self, redis_client=None):
        """
        Initialize orchestrator.
        
        Args:
            redis_client: Optional Redis client for caching/rate limiting
        """
        self.syntax_validator = SyntaxValidator(normalize_plus_address=False)
        self.disposable_detector = DisposableEmailDetector()
        self.dns_checker = DNSChecker()
        self.smtp_validator = SMTPValidator()
        self.scoring_engine = ScoringEngine()
        self.cache = SyncCache(redis_client)
        self.rate_limiter = SyncRateLimiter(redis_client)
    
    def verify(self, email: str) -> VerificationResult:
        """
        Verify email address through complete pipeline.
        
        Args:
            email: Email address to verify
            
        Returns:
            VerificationResult with confidence score and signals
        """
        signals = VerificationSignals()
        reasons = []
        
        # 1. Syntax & Normalization
        is_valid, normalized_email, error = self.syntax_validator.validate_and_normalize(email)
        signals.syntax = is_valid
        
        if not is_valid:
            confidence, _ = self.scoring_engine.calculate_confidence(signals)
            status = self.scoring_engine.determine_status(confidence, signals)
            return VerificationResult(
                email=email,
                status=status,
                confidence=confidence,
                signals=signals,
                reasons=[f"Syntax error: {error}"]
            )
        
        email = normalized_email
        domain = self.syntax_validator.extract_domain(email)
        
        if not domain:
            return VerificationResult(
                email=email,
                status="invalid",
                confidence=0.0,
                signals=signals,
                reasons=["Could not extract domain"]
            )
        
        # 2. Disposable Email Detection (early exit if disposable)
        signals.disposable = self.disposable_detector.is_disposable(domain)
        
        if signals.disposable:
            # Early exit for disposable emails
            confidence, reasons = self.scoring_engine.calculate_confidence(signals)
            status = self.scoring_engine.determine_status(confidence, signals)
            return VerificationResult(
                email=email,
                status=status,
                confidence=confidence,
                signals=signals,
                reasons=reasons
            )
        
        # 3. Role-Based Detection
        signals.role_based = self.syntax_validator.is_role_based(email)
        
        # 4. DNS & Domain Health Checks
        # Check cache first
        dns_health = self.cache.get_dns_health(domain)
        
        if not dns_health:
            dns_health = self.dns_checker.get_dns_health(domain)
            self.cache.set_dns_health(domain, dns_health)
        
        signals.mx = dns_health.get("mx_exists", False)
        signals.spf = dns_health.get("spf", False)
        signals.dmarc = dns_health.get("dmarc", False)
        signals.dns_health = dns_health
        
        # If no MX, we can't proceed further
        if not signals.mx:
            confidence, reasons = self.scoring_engine.calculate_confidence(signals)
            status = self.scoring_engine.determine_status(confidence, signals)
            return VerificationResult(
                email=email,
                status=status,
                confidence=confidence,
                signals=signals,
                reasons=reasons
            )
        
        # 5. Catch-All Detection (cached, once per domain)
        catch_all_status = self.cache.get_catch_all_status(domain)
        
        if catch_all_status is None and self.smtp_validator.should_probe(domain):
            # Check rate limit
            allowed, _ = self.rate_limiter.check_domain_limit(domain)
            
            if allowed:
                mx_records = dns_health.get("mx_records", [])
                if mx_records:
                    mx_host = mx_records[0]["host"]
                    catch_all_status = self.smtp_validator.check_catch_all(
                        domain, mx_host
                    )
                    if catch_all_status is not None:
                        self.cache.set_catch_all_status(domain, catch_all_status)
        
        signals.catch_all = catch_all_status
        
        # 6. SMTP Handshake Validation (if safe to probe)
        if self.smtp_validator.should_probe(domain):
            allowed, _ = self.rate_limiter.check_domain_limit(domain)
            
            if allowed:
                mx_records = dns_health.get("mx_records", [])
                if mx_records:
                    mx_host = mx_records[0]["host"]
                    smtp_status, smtp_error = self.smtp_validator.validate_smtp(
                        email, mx_host
                    )
                    signals.smtp = smtp_status
                    if smtp_error:
                        reasons.append(f"SMTP: {smtp_error}")
        
        # 7. Calculate final score
        confidence, score_reasons = self.scoring_engine.calculate_confidence(signals)
        status = self.scoring_engine.determine_status(confidence, signals)
        
        # Combine all reasons
        all_reasons = score_reasons + reasons
        
        return VerificationResult(
            email=email,
            status=status,
            confidence=confidence,
            signals=signals,
            reasons=all_reasons
        )
