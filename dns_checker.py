"""DNS and domain health checks."""
import dns.resolver
import dns.exception
from typing import Dict, List, Optional, Tuple
import socket
import time
from config import config


class DNSChecker:
    """DNS resolution and domain health checks."""
    
    def __init__(self, timeout: int = None):
        """
        Initialize DNS checker.
        
        Args:
            timeout: DNS query timeout in seconds
        """
        self.timeout = timeout or config.DNS_TIMEOUT
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = self.timeout
        self.resolver.lifetime = self.timeout
    
    def check_mx_records(self, domain: str) -> Tuple[bool, List[Dict[str, any]]]:
        """
        Check MX records for domain.
        
        Returns:
            Tuple of (has_mx, mx_records_list)
        """
        try:
            mx_records = self.resolver.resolve(domain, 'MX')
            mx_list = []
            
            for mx in mx_records:
                mx_list.append({
                    "host": str(mx.exchange).rstrip('.'),
                    "priority": int(mx.preference),
                })
            
            # Sort by priority
            mx_list.sort(key=lambda x: x["priority"])
            
            return True, mx_list
            
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException):
            return False, []
        except Exception:
            return False, []
    
    def check_a_records(self, domain: str) -> Tuple[bool, List[str]]:
        """
        Check A records for domain.
        
        Returns:
            Tuple of (has_a, ip_addresses)
        """
        try:
            a_records = self.resolver.resolve(domain, 'A')
            ips = [str(record) for record in a_records]
            return True, ips
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException):
            return False, []
        except Exception:
            return False, []
    
    def check_aaaa_records(self, domain: str) -> Tuple[bool, List[str]]:
        """
        Check AAAA records for domain.
        
        Returns:
            Tuple of (has_aaaa, ipv6_addresses)
        """
        try:
            aaaa_records = self.resolver.resolve(domain, 'AAAA')
            ips = [str(record) for record in aaaa_records]
            return True, ips
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException):
            return False, []
        except Exception:
            return False, []
    
    def check_txt_records(self, domain: str) -> List[str]:
        """
        Get all TXT records for domain.
        
        Returns:
            List of TXT record strings
        """
        try:
            txt_records = self.resolver.resolve(domain, 'TXT')
            return [b''.join(record.strings).decode('utf-8', errors='ignore') for record in txt_records]
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.DNSException):
            return []
        except Exception:
            return []
    
    def check_spf(self, domain: str) -> bool:
        """
        Check if domain has SPF record.
        
        Returns:
            True if SPF record exists
        """
        txt_records = self.check_txt_records(domain)
        
        for record in txt_records:
            if record.startswith("v=spf1"):
                return True
        
        return False
    
    def check_dmarc(self, domain: str) -> bool:
        """
        Check if domain has DMARC record.
        
        Returns:
            True if DMARC record exists
        """
        # Check _dmarc subdomain
        dmarc_domains = [f"_dmarc.{domain}", domain]
        
        for dmarc_domain in dmarc_domains:
            txt_records = self.check_txt_records(dmarc_domain)
            for record in txt_records:
                if record.startswith("v=DMARC1"):
                    return True
        
        return False
    
    def get_dns_health(self, domain: str) -> Dict[str, any]:
        """
        Get comprehensive DNS health information.
        
        Returns:
            Dictionary with DNS health signals
        """
        has_mx, mx_records = self.check_mx_records(domain)
        has_a, a_records = self.check_a_records(domain)
        has_aaaa, aaaa_records = self.check_aaaa_records(domain)
        has_spf = self.check_spf(domain)
        has_dmarc = self.check_dmarc(domain)
        
        return {
            "mx_exists": has_mx,
            "mx_records": mx_records,
            "a_exists": has_a,
            "a_records": a_records[:3],  # Limit to first 3
            "aaaa_exists": has_aaaa,
            "spf": has_spf,
            "dmarc": has_dmarc,
            "mx_priority_sane": self._check_mx_priority_sanity(mx_records),
        }
    
    def _check_mx_priority_sanity(self, mx_records: List[Dict[str, any]]) -> bool:
        """Check if MX priorities are reasonable."""
        if not mx_records:
            return False
        
        # Check if priorities are in reasonable range (0-65535)
        for mx in mx_records:
            priority = mx.get("priority", 99999)
            if priority < 0 or priority > 65535:
                return False
        
        return True
