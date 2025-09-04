#!/usr/bin/env python3
"""
Debug script to test Google OAuth configuration with Supabase
"""

import os
import jwt
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

def main():
    print("🔍 Google OAuth Configuration Debug")
    print("=" * 50)
    
    # Environment check
    supabase_url = os.getenv("SUPABASE_URL")
    anon_key = os.getenv("SUPABASE_ANON_KEY")
    
    print(f"📍 Supabase URL: {supabase_url}")
    print(f"🔑 Anon Key (first 20): {anon_key[:20]}...")
    print()
    
    # Create Supabase client
    try:
        supabase = create_client(supabase_url, anon_key)
        print("✅ Supabase client created successfully")
    except Exception as e:
        print(f"❌ Failed to create Supabase client: {e}")
        return
    
    # Test with a sample JWT token structure that matches what we're getting
    sample_token_payload = {
        "aud": "1020264731250-8ujbr59iem013bmnanp2i7739p3t8kms.apps.googleusercontent.com",
        "iss": "https://accounts.google.com", 
        "email": "hdbooks15@gmail.com",
        "nonce": "OvKqzqRpLMuFUZW8A4kRtIhdAT-7aQVq0W-X5HDkyrQ"
    }
    
    print("📋 Sample token payload (matching what we receive):")
    for key, value in sample_token_payload.items():
        print(f"  - {key}: {value}")
    print()
    
    # Key information to verify in Supabase dashboard
    print("🎯 Configuration to verify in Supabase:")
    print("   https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/auth/providers")
    print()
    print("   ✓ Google Provider should be ENABLED")
    print("   ✓ Client IDs should include:")
    print("     - iOS: 1020264731250-8ujbr59iem013bmnanp2i7739p3t8kms.apps.googleusercontent.com")
    print("     - Web: [your-web-client-id].apps.googleusercontent.com")
    print("   ✓ Client Secret should be from your WEB OAuth client")
    print("   ✓ Skip nonce checks should be ENABLED")
    print()
    
    # Test the actual auth endpoint manually
    print("🧪 Testing auth endpoint availability...")
    try:
        # This is what our Flutter app is trying to do
        import requests
        
        auth_url = f"{supabase_url}/auth/v1/token?grant_type=id_token"
        headers = {
            "apikey": anon_key,
            "Authorization": f"Bearer {anon_key}",
            "Content-Type": "application/json"
        }
        
        # Test if the endpoint is accessible
        test_response = requests.get(f"{supabase_url}/auth/v1/settings", headers=headers)
        print(f"   Auth settings endpoint: {test_response.status_code}")
        
        if test_response.status_code == 200:
            settings = test_response.json()
            providers = settings.get("external", {})
            print(f"   Available providers: {list(providers.keys())}")
            
            google_config = providers.get("google", {})
            if google_config:
                print("   ✅ Google provider is configured")
                print(f"   Enabled: {google_config.get('enabled', False)}")
            else:
                print("   ❌ Google provider not found in settings")
        else:
            print(f"   ❌ Failed to get auth settings: {test_response.text}")
            
    except Exception as e:
        print(f"   ⚠️ Could not test auth endpoint: {e}")
    
    print()
    print("🔧 Next steps:")
    print("1. Verify Google provider configuration in Supabase dashboard")
    print("2. Ensure both iOS and Web client IDs are properly configured")
    print("3. Double-check client secret is from the Web OAuth client")
    print("4. Make sure 'Skip nonce checks' is enabled and saved")

if __name__ == "__main__":
    main()