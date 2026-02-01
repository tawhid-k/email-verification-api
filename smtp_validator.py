"""Safe SMTP handshake validation."""
import socket
import ssl
import time
import random
import string
from typing import Optional, Literal, Tuple
from config import config


class SMTPValidator:
    """RFC-compliant SMTP validation with safety measures."""
    
    def __init__(self, timeout: int = None):
        """
        Initialize SMTP validator.
        
        Args:
            timeout: Connection timeout in seconds
        """
        self.timeout = timeout or config.SMTP_TIMEOUT
        self.max_retries = config.SMTP_MAX_RETRIES
        self.backoff_base = config.SMTP_BACKOFF_BASE
    
    def should_probe(self, domain: str) -> bool:
        """
        Determine if SMTP probing should be performed.
        
        Args:
            domain: Domain to check
            
        Returns:
            True if safe to probe, False otherwise
        """
        domain_lower = domain.lower()
        
        # Skip major providers
        if domain_lower in config.MAJOR_PROVIDERS:
            return False
        
        # Additional checks can be added here (rate limiting, IP reputation, etc.)
        return True
    
    def is_major_provider_mx(self, mx_host: str) -> bool:
        """
        Check if MX host belongs to a major provider.
        
        Args:
            mx_host: MX hostname
            
        Returns:
            True if major provider, False otherwise
        """
        mx_lower = mx_host.lower()
        for provider in config.MAJOR_MX_PROVIDERS:
            if provider in mx_lower:
                return True
        return False
    
    def validate_smtp(
        self,
        email: str,
        mx_host: str,
        mx_port: int = 25,
        use_tls: bool = True
    ) -> Tuple[Literal["pass", "soft_fail", "invalid", "unknown"], Optional[str]]:
        """
        Perform safe SMTP handshake validation.
        
        Args:
            email: Email address to validate
            mx_host: MX hostname
            mx_port: SMTP port (25, 587, etc.)
            use_tls: Attempt TLS if available
            
        Returns:
            Tuple of (status, error_message)
        """
        if not self.should_probe(email.split("@")[1]):
            return "unknown", "Domain skipped (major provider or rate limited)"
        
        sock = None
        try:
            # Connect with timeout
            sock = socket.create_connection((mx_host, mx_port), timeout=self.timeout)
            
            # Read greeting
            response = self._read_response(sock)
            if not response.startswith("220"):
                return "soft_fail", f"Invalid greeting: {response}"
            
            # HELO/EHLO with proper hostname
            helo_hostname = self._get_helo_hostname()
            self._send_command(sock, f"EHLO {helo_hostname}")
            response = self._read_response(sock)
            
            # Fallback to HELO if EHLO fails
            if not response.startswith("250"):
                self._send_command(sock, f"HELO {helo_hostname}")
                response = self._read_response(sock)
                if not response.startswith("250"):
                    return "soft_fail", f"HELO/EHLO failed: {response}"
            
            # Try STARTTLS if available
            if use_tls and mx_port == 25:
                # Check if STARTTLS is supported in EHLO response (simplified check)
                self._send_command(sock, "STARTTLS")
                response = self._read_response(sock)
                if response.startswith("220"):
                    try:
                        context = ssl.create_default_context()
                        sock = context.wrap_socket(sock, server_hostname=mx_host)
                        
                        # IMPORTANT: Must send EHLO/HELO again after TLS handshake
                        self._send_command(sock, f"EHLO {helo_hostname}")
                        response = self._read_response(sock)
                        if not response.startswith("250"):
                            self._send_command(sock, f"HELO {helo_hostname}")
                            response = self._read_response(sock)
                            if not response.startswith("250"):
                                return "soft_fail", f"Post-TLS HELO failed: {response}"
                                
                    except Exception as e:
                        return "soft_fail", f"TLS failed: {str(e)}"
            
            # MAIL FROM (aligned domain)
            domain = email.split("@")[1]
            mail_from = f"MAIL FROM:<noreply@{domain}>"
            self._send_command(sock, mail_from)
            response = self._read_response(sock)
            if not response.startswith("250"):
                return "soft_fail", f"MAIL FROM failed: {response}"
            
            # RCPT TO (single check, no enumeration)
            self._send_command(sock, f"RCPT TO:<{email}>")
            response = self._read_response(sock)
            
            # Parse response
            if response.startswith("250"):
                return "pass", None
            elif response.startswith("450"):  # Mailbox temporarily unavailable
                return "soft_fail", "Mailbox temporarily unavailable"
            elif response.startswith("451"):  # Local error
                return "soft_fail", "Server error"
            elif response.startswith("421"):  # Service not available
                return "soft_fail", "Service not available"
            elif response.startswith("550"):  # Mailbox does not exist
                # 550 is a hard failure - mailbox doesn't exist
                return "invalid", "Mailbox does not exist"
            elif response.startswith("551"):  # User not local
                return "invalid", "User not local"
            elif response.startswith("553"):  # Mailbox name not allowed
                return "invalid", "Mailbox name not allowed"
            else:
                return "soft_fail", f"Unexpected response: {response}"
            
        except socket.timeout:
            return "soft_fail", "Connection timeout"
        except socket.error as e:
            return "soft_fail", f"Connection error: {str(e)}"
        except Exception as e:
            return "soft_fail", f"Validation error: {str(e)}"
        finally:
            if sock:
                try:
                    # Early disconnect (no DATA command, no QUIT)
                    sock.close()
                except:
                    pass
    
    def _send_command(self, sock: socket.socket, command: str):
        """Send SMTP command."""
        sock.sendall(f"{command}\r\n".encode('utf-8'))
    
    def _read_response(self, sock: socket.socket, timeout: float = 5.0) -> str:
        """Read SMTP response."""
        sock.settimeout(timeout)
        response = b""
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            response += chunk
            if b"\r\n" in response:
                break
        
        return response.decode('utf-8', errors='ignore').strip()
    
    def _get_helo_hostname(self) -> str:
        """Get proper HELO hostname (should match PTR)."""
        # In production, this should return the actual hostname
        # For now, return a generic but valid hostname
        return socket.getfqdn() or "mail.example.com"
    
    def check_catch_all(
        self,
        domain: str,
        mx_host: str,
        mx_port: int = 25
    ) -> Optional[bool]:
        """
        Check if domain is catch-all (accepts all emails).
        
        WARNING: Only call this once per domain with caching!
        
        Args:
            domain: Domain to check
            mx_host: MX hostname
            mx_port: SMTP port
            
        Returns:
            True if catch-all, False if not, None if unknown
        """
        if not self.should_probe(domain):
            return None
        
        # Generate random non-existent email
        random_local = ''.join(random.choices(string.ascii_lowercase + string.digits, k=16))
        test_email = f"{random_local}@{domain}"
        
        status, _ = self.validate_smtp(test_email, mx_host, mx_port)
        
        # If random email is accepted, likely catch-all
        if status == "pass":
            return True
        elif status == "soft_fail":
            # Check error message to determine
            return None
        else:
            return False
