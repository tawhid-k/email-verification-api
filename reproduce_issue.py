from models import VerificationSignals
from scoring_engine import ScoringEngine

def test_scoring():
    engine = ScoringEngine()
    signals = VerificationSignals()
    
    # Set signals simulating the reported issue
    signals.syntax = True
    signals.mx = True
    signals.smtp = "soft_fail"
    signals.catch_all = None
    signals.role_based = False
    signals.disposable = False
    signals.spf = True
    signals.dmarc = True
    
    confidence, reasons = engine.calculate_confidence(signals)
    status = engine.determine_status(confidence, signals)
    
    print(f"Confidence: {confidence}")
    print(f"Status: {status}")
    print(f"Reasons: {reasons}")

if __name__ == "__main__":
    test_scoring()
