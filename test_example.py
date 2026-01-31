"""Example script to test the email verification API."""
import requests
import json


API_BASE = "http://localhost:8000"


def test_single_verification():
    """Test single email verification."""
    print("Testing single email verification...")
    
    email = "test@example.com"
    response = requests.post(f"{API_BASE}/verify", params={"email": email})
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Email: {result['email']}")
        print(f"   Status: {result['status']}")
        print(f"   Confidence: {result['confidence']:.2f}")
        print(f"   Signals:")
        for key, value in result['signals'].items():
            print(f"     - {key}: {value}")
        print(f"   Reasons: {', '.join(result['reasons'][:3])}")
    else:
        print(f"❌ Error: {response.status_code} - {response.text}")


def test_batch_verification():
    """Test batch email verification."""
    print("\nTesting batch email verification...")
    
    emails = [
        "test@example.com",
        "invalid@nonexistent-domain-xyz-123.com",
        "admin@company.com",
        "user@gmail.com",
    ]
    
    payload = {"emails": emails}
    response = requests.post(
        f"{API_BASE}/verify/batch",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Processed: {result['processed']} emails")
        
        for res in result['results']:
            status_emoji = "✅" if res['status'] == "safe" else "⚠️" if res['status'] == "risky" else "❌"
            print(f"\n{status_emoji} {res['email']}")
            print(f"   Status: {res['status']} | Confidence: {res['confidence']:.2f}")
    else:
        print(f"❌ Error: {response.status_code} - {response.text}")


def test_health():
    """Test health endpoint."""
    print("\nTesting health endpoint...")
    
    response = requests.get(f"{API_BASE}/health")
    
    if response.status_code == 200:
        health = response.json()
        print(f"✅ Status: {health['status']}")
        print(f"   Redis: {health['redis']}")
    else:
        print(f"❌ Error: {response.status_code}")


if __name__ == "__main__":
    print("=" * 50)
    print("Email Verification API Test Script")
    print("=" * 50)
    
    try:
        test_health()
        test_single_verification()
        test_batch_verification()
        
        print("\n" + "=" * 50)
        print("Tests completed!")
        print("=" * 50)
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to API.")
        print("   Make sure the server is running:")
        print("   python main.py")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
