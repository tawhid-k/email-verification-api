"""Confidence scoring engine for email verification."""
from typing import List, Tuple
from models import VerificationSignals


class ScoringEngine:
    """Calculate confidence scores from verification signals."""
    
    # Weights for different signals
    WEIGHTS = {
        "syntax": 0.15,
        "mx": 0.20,
        "smtp": 0.25,
        "catch_all": 0.10,
        "role_based": -0.10,  # Negative weight (reduces confidence)
        "disposable": -0.30,  # Strong negative weight
        "spf": 0.10,
        "dmarc": 0.10,
    }
    
    def calculate_confidence(self, signals: VerificationSignals) -> Tuple[float, List[str]]:
        """
        Calculate confidence score and reasons.
        
        Returns:
            Tuple of (confidence_score, reasons_list)
        """
        confidence = 0.5  # Start with neutral
        reasons = []
        
        # Syntax check
        if signals.syntax:
            confidence += self.WEIGHTS["syntax"]
            reasons.append("Valid email syntax")
        else:
            confidence = 0.0
            reasons.append("Invalid email syntax")
            return confidence, reasons
        
        # MX records
        if signals.mx:
            confidence += self.WEIGHTS["mx"]
            reasons.append("Domain has MX records")
        else:
            confidence -= 0.3
            reasons.append("No MX records found")
        
        # SMTP validation
        if signals.smtp == "pass":
            confidence += self.WEIGHTS["smtp"]
            reasons.append("SMTP validation passed")
        elif signals.smtp == "invalid":
            # SMTP confirmed mailbox doesn't exist - strong negative
            confidence -= 0.5
            reasons.append("SMTP validation failed - mailbox does not exist")
        elif signals.smtp == "soft_fail":
            # Soft fail is now neutral/slightly negative - we couldn't verify
            confidence -= 0.1
            reasons.append("SMTP validation inconclusive")
        else:
            reasons.append("SMTP validation not performed")
        
        # Catch-all
        if signals.catch_all is True:
            confidence += self.WEIGHTS["catch_all"]
            reasons.append("Domain appears to be catch-all")
        elif signals.catch_all is False:
            # Not catch-all is actually good (more specific)
            confidence += 0.05
            reasons.append("Domain is not catch-all")
        
        # Role-based (negative)
        if signals.role_based:
            confidence += self.WEIGHTS["role_based"]
            reasons.append("Email appears to be role-based (risky)")
        
        # Disposable (strong negative)
        if signals.disposable:
            confidence += self.WEIGHTS["disposable"]
            reasons.append("Domain is disposable/temporary")
        
        # SPF
        if signals.spf:
            confidence += self.WEIGHTS["spf"]
            reasons.append("Domain has SPF record")
        else:
            confidence -= 0.05
            reasons.append("No SPF record found")
        
        # DMARC
        if signals.dmarc:
            confidence += self.WEIGHTS["dmarc"]
            reasons.append("Domain has DMARC record")
        else:
            confidence -= 0.03
            reasons.append("No DMARC record found")
            
        # Cap confidence if SMTP validation was attempted but inconclusive (soft_fail)
        # We cannot be 100% sure the user exists if we couldn't complete the handshake
        if signals.smtp == "soft_fail" and confidence > 0.7:
             # Exception: If the domain uses a major provider (Google, Outlook, etc.)
             # We can trust it more because they are reliable, even if we can't probe them
             # due to network restrictions or their anti-spam blocks.
             is_major_provider = False
             if signals.dns_health and "mx_records" in signals.dns_health:
                 from config import config
                 mx_records = signals.dns_health["mx_records"]
                 for record in mx_records:
                     mx_host = record.get("host", "").lower()
                     for provider in config.MAJOR_MX_PROVIDERS:
                         if provider in mx_host:
                             is_major_provider = True
                             break
                     if is_major_provider:
                         break
             
             if is_major_provider:
                 # Allow higher confidence for major providers
                 # But verify we at least have other good signals
                 if confidence > 0.85:
                     confidence = 0.85  # Cap at safe (0.85) but not perfect (1.0)
                 reasons.append("Domain uses trusted major provider - assumed safe")
             else:
                 confidence = 0.7
                 reasons.append("Confidence capped due to inconclusive SMTP")
        
        # Clamp confidence to [0.0, 1.0]
        confidence = max(0.0, min(1.0, confidence))
        
        return confidence, reasons
    
    def determine_status(self, confidence: float, signals: VerificationSignals) -> str:
        """
        Determine status from confidence and signals.
        
        Returns:
            "safe", "risky", or "invalid"
        """
        # Invalid if syntax is wrong
        if not signals.syntax:
            return "invalid"
        
        # Invalid if no MX records
        if not signals.mx:
            return "invalid"
        
        # Invalid if disposable
        if signals.disposable:
            return "invalid"
        
        # Invalid if SMTP validation confirms mailbox doesn't exist
        if signals.smtp == "invalid":
            return "invalid"
        
        # Invalid if role-based AND SMTP failed (undeliverable role account)
        if signals.role_based and signals.smtp == "invalid":
            return "invalid"
        
        # Safe if high confidence
        if confidence >= 0.8:
            return "safe"
        
        # Risky for medium confidence or role-based
        if confidence >= 0.5 or signals.role_based:
            return "risky"
        
        # Invalid for low confidence
        return "invalid"
