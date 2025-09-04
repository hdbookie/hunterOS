#!/usr/bin/env python3
"""
Helper script to get fresh API keys from Supabase dashboard
"""

import os
from dotenv import load_dotenv

load_dotenv()

def main():
    print("🔄 Getting Fresh Supabase API Keys")
    print("=" * 50)
    
    print("The current API keys are not working. You need to get fresh keys from:")
    print("🌐 https://app.supabase.com/project/cgsmfhgzddnkpaeyvhyq/settings/api")
    print()
    
    print("📋 Steps:")
    print("1. Open the link above")
    print("2. Look for the 'Project API keys' section")
    print("3. Copy the 'anon public' key (starts with eyJ...)")
    print("4. Copy the 'service_role secret' key (starts with eyJ...)")
    print()
    
    print("🔧 Then update your .env files:")
    print("   Backend: /Users/hunter/hunterOS/backend/.env")
    print("   Frontend: /Users/hunter/hunterOS/hunteros_app/.env")
    print()
    
    current_anon = os.getenv("SUPABASE_ANON_KEY", "")
    current_service = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    
    print("Current keys in .env:")
    print(f"SUPABASE_ANON_KEY={current_anon[:30]}...")
    print(f"SUPABASE_SERVICE_ROLE_KEY={current_service[:30]}...")
    print()
    
    print("✅ What to do next:")
    print("1. Get the keys from the Supabase dashboard")
    print("2. Replace them in both .env files") 
    print("3. Run: python test_supabase_auth.py")
    print("4. If that works, test the Google Sign-In again")

if __name__ == "__main__":
    main()