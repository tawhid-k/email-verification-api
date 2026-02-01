from models import VerificationSignals
from scoring_engine import ScoringEngine

def test_scoring_valid_major_provider():
    engine = ScoringEngine()
    signals = VerificationSignals()
    
    # Simulate signals for dan.pritchard@techsouthwest.co.uk
    signals.syntax = True
    signals.mx = True
    signals.smtp = "soft_fail"  # Connection refused/timeout
    signals.catch_all = None
    signals.role_based = False
    signals.disposable = False
    signals.spf = False
    signals.dmarc = True
    
    # Simulate MX records (Google)
    signals.dns_health = {
        "mx_exists": True,
        "mx_records": [
            {"host": "aspmx.l.google.com", "priority": 1},
            {"host": "alt1.aspmx.l.google.com", "priority": 5}
        ],
        "spf": False,
        "dmarc": True
    }
    
    confidence, reasons = engine.calculate_confidence(signals)
    status = engine.determine_status(confidence, signals)
    
    print(f"Confidence: {confidence}")
    print(f"Status: {status}")
    print(f"Reasons: {reasons}")

if __name__ == "__main__":
    test_scoring_valid_major_provider()
