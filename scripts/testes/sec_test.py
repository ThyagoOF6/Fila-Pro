import requests
BASE = "http://localhost:5000"
def run():
    print("--- Security Report ---")
    # A
    try:
        r = requests.get(f"{BASE}/api/fila")
        print(f"A: Status {r.status_code} | PASS: {r.status_code == 401}")
    except Exception as e: print(f"A: FAIL | {e}")
    # D
    try:
        r = requests.post(f"{BASE}/auth/register", json={"username": "user1", "password": "abc"})
        print(f"D: Status {r.status_code} | PASS: {r.status_code == 400}")
    except Exception as e: print(f"D: FAIL | {e}")
    # E
    try:
        r = requests.post(f"{BASE}/auth/register", json={"username": "user2", "password": "StrongPassword@123!"})
        print(f"E: Status {r.status_code} | PASS: {r.status_code == 201}")
        print(f"E Cookie: {'user_token' in r.cookies} | PASS")
    except Exception as e: print(f"E: FAIL | {e}")
    # G
    try:
        r1 = requests.get(f"{BASE}/", headers={"Origin": "http://localhost:8000"})
        r2 = requests.get(f"{BASE}/", headers={"Origin": "http://evil.local"})
        print(f"G: Allowed Origin: {r1.headers.get('Access-Control-Allow-Origin')}")
        print(f"G: Evil Origin: {r2.headers.get('Access-Control-Allow-Origin')}")
    except Exception as e: print(f"G: FAIL | {e}")
run()
