#!/usr/bin/env python3
"""
Test Supabase Auth API directly to isolate the issue
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

def test_auth_endpoints():
    supabase_url = os.getenv("SUPABASE_URL")
    anon_key = os.getenv("SUPABASE_ANON_KEY")
    
    print("🧪 Testing Supabase Auth Endpoints")
    print("=" * 40)
    print(f"URL: {supabase_url}")
    print(f"Key: {anon_key[:20]}...")
    print()
    
    headers = {
        "apikey": anon_key,
        "Authorization": f"Bearer {anon_key}",
        "Content-Type": "application/json"
    }
    
    # Test 1: Basic auth settings
    print("1️⃣ Testing /auth/v1/settings...")
    try:
        response = requests.get(f"{supabase_url}/auth/v1/settings", headers=headers)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            external_providers = data.get("external", {})
            print(f"   Available providers: {list(external_providers.keys())}")
            
            google_provider = external_providers.get("google", {})
            if google_provider:
                print(f"   Google enabled: {google_provider.get('enabled')}")
            else:
                print("   ❌ Google provider not configured")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Exception: {e}")
    
    print()
    
    # Test 2: Try basic email signup to test if auth is working at all
    print("2️⃣ Testing basic auth functionality...")
    test_payload = {
        "email": "test@example.com",
        "password": "testpassword123"
    }
    
    try:
        response = requests.post(
            f"{supabase_url}/auth/v1/signup",
            json=test_payload,
            headers=headers
        )
        print(f"   Signup test status: {response.status_code}")
        if response.status_code != 200:
            print(f"   Response: {response.text}")
        else:
            print("   ✅ Basic auth endpoints are working")
    except Exception as e:
        print(f"   Exception: {e}")
    
    print()
    
    # Test 3: Check specific Google token endpoint
    print("3️⃣ Testing Google OAuth token endpoint...")
    google_payload = {
        "provider": "google",
        "id_token": "dummy_token_to_test_endpoint"
    }
    
    try:
        response = requests.post(
            f"{supabase_url}/auth/v1/token?grant_type=id_token",
            json=google_payload,
            headers=headers
        )
        print(f"   Google OAuth endpoint status: {response.status_code}")
        print(f"   Response: {response.text}")
        
        if "Invalid API key" in response.text:
            print("   ❌ Still getting Invalid API key error")
        elif "provider not supported" in response.text.lower():
            print("   ❌ Google provider not configured properly")
        elif "invalid" in response.text.lower() and "token" in response.text.lower():
            print("   ✅ Endpoint accessible, just rejecting our dummy token (expected)")
    except Exception as e:
        print(f"   Exception: {e}")

if __name__ == "__main__":
    test_auth_endpoints()