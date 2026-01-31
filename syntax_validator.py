"""Syntax and normalization layer for email validation."""
import re
import idna
from typing import Tuple, Optional
from email_validator import validate_email, EmailNotValidError


class SyntaxValidator:
    """RFC-compliant syntax validation and normalization."""
    
    # Common role-based prefixes
    ROLE_PREFIXES = {
        "admin", "administrator", "info", "support", "help", "contact",
        "sales", "marketing", "noreply", "no-reply", "postmaster",
        "abuse", "webmaster", "hostmaster", "root", "service",
        "mail", "email", "office", "team", "hello", "hi"
    }
    
    def __init__(self, normalize_plus_address: bool = False):
        """
        Initialize syntax validator.
        
        Args:
            normalize_plus_address: If True, normalize plus addresses (user+tag@domain -> user@domain)
        """
        self.normalize_plus_address = normalize_plus_address
    
    def validate_and_normalize(self, email: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Validate email syntax and normalize.
        
        Returns:
            Tuple of (is_valid, normalized_email, error_message)
        """
        try:
            # Use email-validator for RFC compliance
            validated = validate_email(
                email,
                check_deliverability=False,  # We'll do DNS checks separately
                allow_smtputf8=True,
            )
            
            normalized = validated.normalized
            
            # Optional plus-address normalization
            if self.normalize_plus_address and "+" in normalized:
                local, domain = normalized.split("@", 1)
                if "+" in local:
                    normalized = f"{local.split('+')[0]}@{domain}"
            
            return True, normalized, None
            
        except EmailNotValidError as e:
            return False, None, str(e)
        except Exception as e:
            return False, None, f"Validation error: {str(e)}"
    
    def is_role_based(self, email: str) -> bool:
        """
        Detect if email is role-based (admin@, info@, etc.).
        
        Args:
            email: Email address to check
            
        Returns:
            True if role-based, False otherwise
        """
        try:
            local_part = email.split("@")[0].lower()
            # Check if local part starts with any role prefix
            for prefix in self.ROLE_PREFIXES:
                if local_part == prefix or local_part.startswith(f"{prefix}."):
                    return True
            return False
        except (IndexError, AttributeError):
            return False
    
    def extract_domain(self, email: str) -> Optional[str]:
        """Extract domain from email address."""
        try:
            return email.split("@")[1].lower()
        except (IndexError, AttributeError):
            return None
