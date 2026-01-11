import requests
import time

# CONFIG
URL = "http://127.0.0.1:8000/webhook/incoming"
TOKEN = "enterprise_grade_ai_secret" # Must match .env

headers = {"Authorization": f"Bearer {TOKEN}"}

def send_test(msg, direction="inbound"):
    payload = {
        "contact_id": "contact_abc_123",
        "phone": "+2348000000000",
        "message_body": msg,
        "direction": direction
    }
    
    print(f"📩 Sending ({direction}): '{msg}'")
    try:
        resp = requests.post(URL, json=payload, headers=headers)
        print(f"   Server: {resp.status_code} - {resp.json()}")
    except Exception as e:
        print(f"   Error: {e}")
    print("-" * 30)

if __name__ == "__main__":
    print("🚀 Starting AI Agent Tests...\n")

    # 1. Valid User Question
    send_test("Hi, how much does your service cost?", "inbound")
    
    # 2. Wait for background task logs in other terminal
    time.sleep(2)
    
    # 3. Loop Protection Test (Outbound message)
    # The server should IGNORE this to prevent self-replying loops
    print("🛑 Testing Loop Protection...")
    send_test("This is an automated reply.", "outbound")
    
    # 4. Security Test (Bad Token)
    print("🕵️ Testing Security...")
    requests.post(URL, json={}, headers={"Authorization": "Bearer BAD_TOKEN"})
    print("   Check Server Logs for 'Auth Failed'")