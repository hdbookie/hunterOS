#!/usr/bin/env python3
"""
Quick Supabase connection test
Run this after any .env changes to verify connection
"""

import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

def quick_test():
    """Quick connection test"""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY")
    
    try:
        client = create_client(url, key)
        result = client.table("goals").select("id, title").limit(1).execute()
        print(f"✅ Connection OK - Goals table accessible ({len(result.data)} records)")
        return True
    except Exception as e:
        print(f"❌ Connection failed: {str(e)}")
        return False

if __name__ == "__main__":
    quick_test()
