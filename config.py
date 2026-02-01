"""Configuration management for email verification system."""
import os
from typing import List
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Production-safe configuration defaults."""
    
    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    
    # API
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Workers
    MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", "10"))
    
    # Timeouts
    SMTP_TIMEOUT: int = int(os.getenv("SMTP_TIMEOUT", "10"))
    DNS_TIMEOUT: int = int(os.getenv("DNS_TIMEOUT", "5"))
    
    # Rate Limiting
    RATE_LIMIT_PER_DOMAIN: int = int(os.getenv("RATE_LIMIT_PER_DOMAIN", "10"))
    RATE_LIMIT_PER_IP: int = int(os.getenv("RATE_LIMIT_PER_IP", "100"))
    RATE_LIMIT_WINDOW: int = 60  # seconds
    
    # Caching
    CACHE_TTL_DNS: int = int(os.getenv("CACHE_TTL_DNS", "3600"))  # 1 hour
    CACHE_TTL_CATCHALL: int = int(os.getenv("CACHE_TTL_CATCHALL", "86400"))  # 24 hours
    CACHE_TTL_MX: int = 3600  # 1 hour
    
    # Major providers (skip aggressive SMTP probing)
    MAJOR_PROVIDERS: List[str] = [
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "yahoo.com",
        "yahoo.co.uk",
        "ymail.com",
        "ymail.com",
        "aol.com",
    ]
    
    # Major MX providers (to identify Google/Microsoft/Zoho hosted domains)
    MAJOR_MX_PROVIDERS: List[str] = [
        "google.com",
        "googlemail.com",
        "outlook.com",
        "hotmail.com",
        "protection.outlook.com", # Microsoft 365
        "yahoodns.net",
        "zoho.com",
        "zmweb.net", # Zoho
        "protonmail.ch",
        "proton.me",
    ]
    
    # SMTP safe defaults
    SMTP_MAX_RETRIES: int = 2
    SMTP_BACKOFF_BASE: float = 2.0
    SMTP_CONNECT_TIMEOUT: int = 5
    
    # IP warm-up (sticky IPs per domain)
    ENABLE_STICKY_IPS: bool = True
    IP_WARMUP_DELAY: int = 60  # seconds between warm-up checks


config = Config()
