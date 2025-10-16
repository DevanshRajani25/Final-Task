import requests
import traceback

BASE_URL = "http://127.0.0.1:8000"

def call_api(method, url, expected_status, **kwargs):
    """Call API endpoint and return success/fail message."""
    try:
        resp = getattr(requests, method)(url, **kwargs)
        if resp.status_code == expected_status:
            print(f"✅ {method.upper()} {url} - PASSED ({resp.status_code})")
            return resp.json() if resp.content else {}
        else:
            print(f"❌ {method.upper()} {url} - FAILED ({resp.status_code})")
            print("Response:", resp.text)
            return None
    except Exception as e:
        print(f"❌ {method.upper()} {url} - ERROR")
        print(traceback.format_exc())
        return None

# --------- 1. Signup ---------
def test_signup():
    print("\n🧩 Test 1: Signup")
    payload = {"username": "testuser", "password": "pass123"}
    return call_api("post", f"{BASE_URL}/register", 200, json=payload)

# --------- 2. Login ---------
def test_login():
    print("\n🧩 Test 2: Login")
    payload = {"username": "testuser", "password": "pass123"}
    data = call_api("post", f"{BASE_URL}/login", 200, json=payload)
    if data:
        return data.get("access_token"), data.get("refresh_token")
    return None, None

# --------- 3. Change Password ---------
def test_change_password(token):
    print("\n🧩 Test 3: Change Password")
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"old_password": "pass123", "new_password": "newpass"}
    call_api("put", f"{BASE_URL}/change_password", 200, json=payload, headers=headers)

# --------- 4. Reset Password ---------
def test_reset_password():
    print("\n🧩 Test 4: Reset Password")
    payload = {"new_password": "reset123"}
    call_api("put", f"{BASE_URL}/reset_password/testuser", 200, json=payload)

# --------- 5. Soft Delete ---------
def test_soft_delete(token):
    print("\n🧩 Test 5: Soft Delete")
    headers = {"Authorization": f"Bearer {token}"}
    call_api("delete", f"{BASE_URL}/soft_delete", 200, headers=headers)

# --------- 6. Logout ---------
def test_logout(token):
    print("\n🧩 Test 6: Logout")
    headers = {"Authorization": f"Bearer {token}"}
    call_api("delete", f"{BASE_URL}/logout", 200, headers=headers)

# --------- Run All Tests ---------
if __name__ == "__main__":
    print("\n🚀 Starting Authentication API Tests...\n")

    test_signup()
    access_token, refresh_token = test_login()

    if access_token:
        test_change_password(access_token)
        test_soft_delete(access_token)
        test_logout(access_token)
    else:
        print("⚠️ Skipping protected routes — login failed.")

    test_reset_password()

    print("\n🎯 All test cases executed. Check results above.")
