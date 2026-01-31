"""Disposable email domain detection."""
from typing import Set, Optional
import re


class DisposableEmailDetector:
    """Detect temporary/disposable email domains."""
    
    # Known disposable domains (comprehensive list)
    DISPOSABLE_DOMAINS: Set[str] = {
        # Popular disposable services
        "10minutemail.com", "guerrillamail.com", "mailinator.com",
        "tempmail.com", "throwaway.email", "getnada.com",
        "mohmal.com", "temp-mail.org", "yopmail.com",
        "maildrop.cc", "sharklasers.com", "trashmail.com",
        "fakeinbox.com", "mintemail.com", "emailondeck.com",
        "spamgourmet.com", "mailcatch.com", "dispostable.com",
        "tempmailo.com", "tempinbox.co.uk", "tempr.email",
        "throwawaymail.com", "fakemail.net", "fakemailgenerator.com",
        "mailnesia.com", "meltmail.com", "mohmal.com",
        "mytrashmail.com", "nada.email", "nospam.ze.tc",
        "nowmymail.com", "objectmail.com", "obobbo.com",
        "onewaymail.com", "owlmail.com", "pookmail.com",
        "quickinbox.com", "rcpt.at", "recode.me",
        "regbypass.com", "rmqkr.net", "safe-mail.net",
        "sharklasers.com", "smellfear.com", "snakemail.com",
        "soodonims.com", "spam.la", "spamail.de",
        "spambob.com", "spambog.com", "spambog.de",
        "spambox.us", "spamex.com", "spamfree24.org",
        "spamgourmet.com", "spamhole.com", "spamify.com",
        "spaml.com", "spaml.de", "spamobox.com",
        "spamspot.com", "spamthis.co.uk", "speed.1s.fr",
        "supergreatmail.com", "supermailer.jp", "superrito.com",
        "tagyourself.com", "teewars.org", "teleosaurs.xyz",
        "temp-mail.org", "tempail.com", "tempalias.com",
        "tempe-mail.com", "tempemail.biz", "tempemail.com",
        "tempinbox.co.uk", "tempinbox.com", "tempmail.eu",
        "tempmail.it", "tempmail2.com", "tempmailer.com",
        "tempmailer.de", "tempmailo.com", "tempomail.fr",
        "temporarily.de", "temporarioemail.com.br", "tempthe.net",
        "thanksnospam.info", "thankyou2010.com", "thisisnotmyrealemail.com",
        "throwaway.email", "tilien.com", "tmail.ws",
        "tmailinator.com", "toiea.com", "trash-amil.com",
        "trash-mail.at", "trash-mail.com", "trash-mail.de",
        "trash2009.com", "trashemail.de", "trashmail.at",
        "trashmail.com", "trashmail.de", "trashmail.me",
        "trashmail.net", "trashmail.org", "trashymail.com",
        "trialmail.de", "turual.com", "twinmail.de",
        "tyldd.com", "uggsrock.com", "umail.net",
        "uroid.com", "us.af", "venompen.com",
        "veryrealemail.com", "viditag.com", "viewcastmedia.com",
        "viewcastmedia.net", "viewcastmedia.org", "webemail.me",
        "webm4il.info", "wh4f.org", "whyspam.me",
        "willselfdestruct.com", "winemaven.info", "wronghead.com",
        "wuzup.net", "wuzupmail.net", "xagloo.com",
        "xemaps.com", "xents.com", "xmaily.com",
        "xoxy.net", "yapped.net", "yeah.net",
        "yep.it", "yogamaven.com", "yopmail.com",
        "yopmail.fr", "yopmail.net", "youmailr.com",
        "ypmail.webnetic.de", "zippymail.info", "zoemail.org",
        # Additional suspicious domains
        "daikoa.com", "moxkid.com", "oxsus-vadesecure.net",
        "tempmailaddress.com", "fakemailgenerator.net",
    }
    
    # Patterns indicating disposable domains
    DISPOSABLE_PATTERNS = [
        r"^temp.*mail",
        r"^.*temp.*mail.*$",
        r"^.*disposable.*$",
        r"^.*throwaway.*$",
        r"^.*fake.*$",
        r"^.*spam.*$",
        r"^.*trash.*$",
        r"^.*nada.*$",
        r"^.*guerrilla.*$",
        r"^.*mohmal.*$",
        r"^.*10min.*$",
        r"^.*minute.*mail.*$",
        r"^.*getnada.*$",
        r"^.*mailinator.*$",
        r"^.*yopmail.*$",
        r"^.*sharklasers.*$",
        r"^.*meltmail.*$",
        r"^.*maildrop.*$",
        r"^.*emailondeck.*$",
        r"^.*tempmail.*$",
        r"^.*fakemail.*$",
        r"^.*trashmail.*$",
        r"^.*spamgourmet.*$",
        r"^.*mailcatch.*$",
        r"^.*dispostable.*$",
        # Suspicious patterns
        r"^[a-z0-9]{8,}\.com$",  # Random alphanumeric domains (8+ chars)
        r"^.*-.*-.*\.(com|net|org)$",  # Multiple hyphens
        r"^.*vadesecure.*$",  # Specific pattern from user's example
    ]
    
    # Suspicious TLDs often used for disposable emails
    SUSPICIOUS_TLDS: Set[str] = {
        ".tk", ".ml", ".ga", ".cf", ".gq",  # Free TLDs
    }
    
    def __init__(self):
        """Initialize disposable email detector."""
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.DISPOSABLE_PATTERNS]
    
    def is_disposable(self, domain: str) -> bool:
        """
        Check if domain is disposable.
        
        Args:
            domain: Domain to check
            
        Returns:
            True if disposable, False otherwise
        """
        if not domain:
            return False
        
        domain_lower = domain.lower().strip()
        
        # Check known list
        if domain_lower in self.DISPOSABLE_DOMAINS:
            return True
        
        # Check patterns
        for pattern in self.compiled_patterns:
            if pattern.search(domain_lower):
                return True
        
        # Check suspicious TLDs
        for tld in self.SUSPICIOUS_TLDS:
            if domain_lower.endswith(tld):
                # Additional check: if domain looks random, mark as disposable
                # Remove TLD and check if it's mostly random characters
                domain_part = domain_lower[:-len(tld)]
                if len(domain_part) >= 8 and self._looks_random(domain_part):
                    return True
        
        return False
    
    def _looks_random(self, domain_part: str) -> bool:
        """
        Check if domain part looks randomly generated.
        
        Args:
            domain_part: Domain without TLD
            
        Returns:
            True if looks random
        """
        # Check for high ratio of digits or repeated patterns
        digit_ratio = sum(1 for c in domain_part if c.isdigit()) / len(domain_part) if domain_part else 0
        
        # If more than 40% digits, likely random
        if digit_ratio > 0.4:
            return True
        
        # Check for long sequences without vowels (more likely random)
        vowels = set('aeiou')
        consonant_streak = 0
        max_consonant_streak = 0
        
        for char in domain_part:
            if char.isalpha() and char.lower() not in vowels:
                consonant_streak += 1
                max_consonant_streak = max(max_consonant_streak, consonant_streak)
            else:
                consonant_streak = 0
        
        # If very long consonant streak, likely random
        if max_consonant_streak >= 6:
            return True
        
        return False
    
    def add_disposable_domain(self, domain: str):
        """Add domain to disposable list (runtime update)."""
        self.DISPOSABLE_DOMAINS.add(domain.lower().strip())
